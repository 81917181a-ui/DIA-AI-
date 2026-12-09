# -*- coding: utf-8 -*-
"""
チャットで作ったダイヤ（DIA_JSON）を、ExDia（exdia.sekitan.net）のネイティブ形式 .exdia で書き出す。
.exdiaは gzip 圧縮した JSON。.oud2 と違い、各列車に運用番号（operationNumbers）、次の折り返し列車
（nextTurnTrainNumber）、出区・入区（structuredOperations）、各駅の番線（trackIndex）を明示して書けるので、
ExDiaで開いたときに全列車が運用番号つきの編成として始発から終電までつながる。
"""
import gzip
import json
import datetime

from oud2_export import (
    expand_custom_dia, _attach_tracks, _station_track_labels, _track_display_name, service_color,
)

_DISP_PROP = {
    "diaBackColors": ["#FFFFFF"] * 5, "diaMojiColor": "#008040", "diaRessyaColor": "#000000",
    "diaJikuColor": "#008040", "jikokuhyouBackColors": ["#FFFFFF", "#F0F0F0", "#FFFFFF", "#FFFFFF"],
    "stdOpeTimeLowerColor": "#FFE0E0", "stdOpeTimeHigherColor": "#E0FFFF", "stdOpeTimeUndefColor": "#FFFF80",
    "stdOpeTimeIllegalColor": "#A0A0A0", "ekimeiLength": 6, "jikokuhyouRessyaWidth": 6,
    "anySecondIncDec1": 5, "anySecondIncDec2": 15, "displayRessyamei": True, "display2400": False,
    "operationNumberRows": 1, "rawEntries": [],
}
_OP_COLORS = ["#047857", "#C2410C", "#0284C7", "#7C3AED", "#BE123C", "#4D7C0F", "#0F766E", "#B45309"]
DEPOT_MARGIN_SEC = 300


def _train_json(t, direction, n_st, track_labels, uid, type_index):
    stops = t["stops"]
    idxs = sorted([i for i in stops], reverse=(direction == "Nobori"))
    real = [i for i in idxs if stops[i] != (None, None)]
    first, last = real[0], real[-1]
    sparse = {}
    tracks = t.get("tracks") or {}
    for i in range(n_st):
        labels = track_labels[i]
        lab = tracks.get(i)
        tidx = labels.index(lab) if lab in labels else (0 if direction == "Kudari" or len(labels) < 2 else 1)
        if i < min(idxs) or i > max(idxs):
            sparse[str(i)] = {"stopType": "Outside"}
            continue
        v = stops.get(i)
        if v is None or v == (None, None):
            sparse[str(i)] = {"stopType": "Pass", "trackIndex": tidx}
            continue
        e = {"stopType": "Stop"}
        arr, dep = v
        if i != first and arr is not None:
            e["arrivalSeconds"] = int(arr)
        if i != last and dep is not None:
            e["departureSeconds"] = int(dep)
        e["trackIndex"] = tidx
        sparse[str(i)] = e
    return {
        "id": f"tr_{uid}", "direction": direction, "trainTypeIndex": type_index,
        "trainNumber": t.get("train_number", ""), "trainName": "", "stationTimesLength": n_st,
        "stationTimesSparse": sparse,
    }, first, last


def build_exdia_from_custom_dia(custom_dia: dict) -> bytes:
    line_def, kudari, nobori = expand_custom_dia(custom_dia)
    _attach_tracks(line_def, kudari, nobori)  # 番線・運用番号（duty）・出区/入区を付ける
    stations = line_def["stations"]
    types = line_def["service_types"]
    n = len(stations)
    labels = [_station_track_labels(st) for st in stations]

    cum, km = 0, []
    for i in range(n):
        km.append(round(cum / 60.0, 1))
        if i < n - 1:
            cum += line_def["run_times_sec"][i]
    st_json = []
    for i, st in enumerate(stations):
        labs = labels[i]
        major = i in (0, n - 1) or len(labs) >= 4
        st_json.append({
            "id": f"st_{i + 1}", "name": st["name"], "timetableAbbr": "", "diagramAbbr": "",
            "timeFormat": "nobori_chaku" if i == 0 else ("kudari_chaku" if i == n - 1 else "hatsuchaku"),
            "scale": "major" if major else "normal",
            "tracks": [{"id": f"tr_s{i}_{k + 1}", "name": _track_display_name(l), "abbr": str(l)} for k, l in enumerate(labs)],
            "downMain": 0, "upMain": 1 if len(labs) > 1 else 0,
            "diagramTrackOmit": [False] * len(labs), "brunchCoreEkiIndex": None, "loopOriginEkiIndex": None,
            "kilometer": km[i], "standardRuntimeSeconds": None, "canCrossTrains": len(labs) > 1,
            "isDoubleTrackToNext": True,
        })
    type_json = []
    for k, name in enumerate(types):
        col = service_color(name, k)
        type_json.append({
            "id": f"type_{k + 1}", "name": name, "abbr": name[:2], "textColor": col, "fontIndex": 0,
            "backColor": "#FFFFFF", "diagramLineColor": col, "diagramLineStyle": "solid",
            "diagramLineIsBold": False, "diagramLineWidth": 1.4, "stopMarkDrawType": "draw_on_stop",
            "parentIndex": None, "priorityRank": k,
        })

    entries = []  # (direction, t, json, first, last)
    uid = 0
    for direction, trains in (("Kudari", kudari), ("Nobori", nobori)):
        for t in trains:
            uid += 1
            js, f, l = _train_json(t, direction, n, labels, uid, t["service_index"])
            entries.append((direction, t, js, f, l))

    def tstart(e):
        vals = [v for pair in e[1]["stops"].values() for v in pair if v is not None]
        return min(vals) if vals else 0

    def tend(e):
        vals = [v for pair in e[1]["stops"].values() for v in pair if v is not None]
        return max(vals) if vals else 0

    chains = {}
    for e in entries:
        d = e[1].get("duty")
        if d:
            chains.setdefault(d, []).append(e)
    shifts = []
    for k, (duty, items) in enumerate(sorted(chains.items())):
        items.sort(key=tstart)
        shifts.append({"id": f"sh_{duty}", "operationId": duty, "name": f"{duty}運用", "depotName": "",
                       "color": _OP_COLORS[k % len(_OP_COLORS)]})
        for pos, (direction, t, js, f, l) in enumerate(items):
            js["operationNumbers"] = {str(f): [duty]}
            js["assignedOperations"] = [duty]
            if pos + 1 < len(items):
                js["nextTurnTrainNumber"] = items[pos + 1][1].get("train_number", "")
            so = {}
            if pos == 0:
                dep = js["stationTimesSparse"][str(f)].get("departureSeconds")
                if dep is not None:
                    so[str(f)] = [{"id": f"op_out_{duty}", "kind": "depot_out_in", "side": "B",
                                   "timeSeconds": max(0, int(dep) - DEPOT_MARGIN_SEC), "operationNumbers": [duty]}]
            if pos == len(items) - 1:
                arr = js["stationTimesSparse"][str(l)].get("arrivalSeconds")
                if arr is not None:
                    so[str(l)] = [{"id": f"op_in_{duty}", "kind": "depot_out_in", "side": "A",
                                   "timeSeconds": int(arr) + DEPOT_MARGIN_SEC}]
            if so:
                js["structuredOperations"] = so

    dia_name = custom_dia.get("dia_name") or "お願いしたダイヤ"
    ks = sorted([e for e in entries if e[0] == "Kudari"], key=tstart)
    ns = sorted([e for e in entries if e[0] == "Nobori"], key=tstart)
    project = {
        "fileType": "OuDiaSecond.1.18", "fileTypeAppComment": "ex-dia", "name": line_def["line_name"],
        "kudariAlias": "", "noboriAlias": "", "kitenSeconds": 14400, "diagramDefaultDistanceSeconds": 180,
        "enableOperation": "normal", "operationNumberReverse": False, "operationCrossKitenJikoku": True,
        "kijunDiaIndex": 0, "headwaySecondMinimum": 120, "headwaySecond": 300,
        "comment": "鉄道ダイヤ作成専門AIで作成", "stations": st_json, "trainTypes": type_json,
        "dispProp": _DISP_PROP,
        "diagrams": [{
            "id": "dia_1", "name": dia_name, "mainBackColorIndex": 0, "subBackColorIndex": 1,
            "backPatternIndex": 0, "patternDiagramPreviewCycleSecond": 3600, "depotTracks": [],
            "trackOccupancies": [], "operationShifts": shifts,
            "calendarRule": {"enabled": True, "weekdays": ["mon", "tue", "wed", "thu", "fri"], "holidayPolicy": "exclude"},
            "kudari": [e[2] for e in ks], "nobori": [e[2] for e in ns],
        }],
    }
    doc = {
        "format": "ex-dia", "version": 2, "minReaderVersion": 2, "appVersion": "1.6.1",
        "savedAt": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z"), "activeDiagramIndex": 0,
        "integrity": {"stationCount": n, "trainTypeCount": len(types), "diagramCount": 1,
                      "totalTrainCount": len(entries)},
        "project": project,
    }
    return gzip.compress(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0)
