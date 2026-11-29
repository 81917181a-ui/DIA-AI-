"""
運転表の「番線」欄用の番線割り当て。

stations_data.TRACK_INFO（駅ごとの番線の役割）をもとに、列車ごと・駅ごとの番線を決める。
- 向き（千鳥方面・尾羽原方面など）に合う番線を選ぶ
- 待避する列車は待避線、追い越す列車は本線（通過線がある駅は通過線）
- 折り返す列車は、到着と次の発車で同じ番線（折り返し専用線がある駅はそれを優先）
- 同じ向きの番線が複数ある駅は、同時に使わないよう空いている番線から使う
- 番線情報のない駅は空欄
"""
from stations_data import TRACK_INFO, TRACK_INFO_BY_LINE

K, N = "Kudari", "Nobori"
_MARGIN_SEC = 20
MAX_ARRIVAL_DELAY_SEC = 300  # 番線が空くのを待つ（到着を遅らせる）最大の秒数


def _delay_arrival(info, p, delta):
    """終着駅（折り返し駅）への到着をdelta秒遅らせる。運転表の行と元の列車データの両方を直す。"""
    rows, idxs = info.get("rows"), info.get("row_idx")
    if not rows or not idxs or p != len(rows) - 1:
        return False
    name, arr, dep, note = rows[p]
    if not isinstance(arr, (int, float)):
        return False
    new_arr = int(arr) + delta
    rows[p] = (name, new_arr, dep, (note + " " if note else "") + "場内停車（番線の空き待ち）")
    t = info.get("internal")
    if t is not None and idxs[p] in t["stops"]:
        a, d = t["stops"][idxs[p]]
        t["stops"][idxs[p]] = (new_arr, d)
    if info.get("terminus_time") is not None:
        info["terminus_time"] = new_arr
    return True


def _sec(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return int(v)
    try:
        parts = [int(x) for x in str(v).split(":")]
    except ValueError:
        return None
    while len(parts) < 3:
        parts.append(0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def _tracks_for(name, seg_line):
    return TRACK_INFO_BY_LINE.get((name, seg_line)) or TRACK_INFO.get(name)


def _pair(line_def, a, b):
    """駅a→駅b（隣どうし）を走るときの (路線キー, その路線の並び順に対する向き)。"""
    hi = max(a, b)
    st = line_def["stations"][hi]
    line = st.get("seg_line", line_def["key"])
    fwd = st.get("seg_fwd", True)
    return line, (K if (fwd == (b > a)) else N)


def _flip(h):
    return (h[0], N if h[1] == K else K)


def _is_main(t, heading):
    return t["role"] == "main" or heading in t["also_main"]


def _match(t, heading):
    return t["heads"] is None or heading in t["heads"]


def _candidates(tracks, kind, heading, in_line, out_line):
    """kind: stop/pass/hold/origin/term/turn。優先順の番線リストを返す。"""
    pool = [t for t in tracks if t["role"] != "other"]
    exact = [t for t in pool if _match(t, heading) and t["role"] != "turnback"]
    if not exact and heading is not None:
        exact = [t for t in pool if _match(t, _flip(heading)) and t["role"] != "turnback"]
    turnbacks = [
        t for t in pool
        if t["role"] == "turnback" and (t["in_lines"] is None or in_line in t["in_lines"] or out_line in t["in_lines"])
    ]
    mains = [t for t in exact if _is_main(t, heading) and t["role"] != "pass"]
    refuges = [t for t in exact if t["role"] == "refuge" and heading not in t["also_main"]]
    passes = [t for t in exact if t["role"] == "pass"]

    if kind == "pass":
        return passes + mains
    if kind == "hold":
        return refuges + mains
    if kind in ("turn", "origin"):
        # 折り返し・始発は、折り返し専用線があればそれを優先
        order = turnbacks + mains + refuges
    elif kind == "term":
        order = mains + turnbacks + refuges
    else:
        order = mains + refuges  # stop
    if kind == "stop":
        return order
    # 始発・折り返し・終着は、向きに合う番線がすべて使用中のとき他の番線も使う
    # （停車中の列車どうしが同じ番線に重ならないように）
    spare = [t for t in pool if t["role"] in ("main", "refuge") and t not in order]
    return order + spare


def annotate_tracks(line_def: dict, formations: list) -> int:
    """
    編成ごとの列車リスト（運転表と同じ formations）に、各行の番線 info["tracks"] を書き込む。
    折り返し駅の番線が足りないときは、到着を最大5分まで遅らせて空きを待つ（場内停車）。遅らせた列車数を返す。
    infoには "row_idx"（各行の駅インデックス）が必要。無い列車は何もしない。
    """
    events = []
    for trains in formations:
        for k, info in enumerate(trains):
            idxs = info.get("row_idx")
            rows = info.get("rows")
            if not idxs or not rows or len(idxs) != len(rows):
                continue
            info["tracks"] = [""] * len(rows)
            nxt = trains[k + 1] if k + 1 < len(trains) else None
            nxt_idxs = nxt.get("row_idx") if nxt else None
            prv = trains[k - 1] if k > 0 else None
            prv_idxs = prv.get("row_idx") if prv else None
            last = len(idxs) - 1
            for p, idx in enumerate(idxs):
                name, arr, dep, note = rows[p]
                arr_s, dep_s = _sec(arr), _sec(dep)
                in_h = _pair(line_def, idxs[p - 1], idx) if p > 0 else None
                out_h = _pair(line_def, idx, idxs[p + 1]) if p < last else None
                seg_line = line_def["stations"][idx].get("seg_line", line_def["key"])
                tracks = _tracks_for(name, seg_line)
                if not tracks:
                    continue
                if p == 0 and prv_idxs and prv_idxs[-1] == idx and len(prv_idxs) > 1:
                    continue  # 前の列車の到着と同じ番線（折り返し）。到着側で決める
                if p == last:
                    turn = bool(nxt_idxs and nxt_idxs[0] == idx and len(nxt_idxs) > 1)
                    if turn:
                        heading = _pair(line_def, nxt_idxs[0], nxt_idxs[1])
                        nrow = nxt["rows"][0]
                        end = _sec(nrow[2]) if _sec(nrow[2]) is not None else (arr_s or 0) + 180
                        links = [(info, p), (nxt, 0)]
                        kind, out_line = "turn", heading[0]
                    else:
                        heading = in_h
                        end = (arr_s or 0) + 180
                        links, kind, out_line = [(info, p)], "term", None
                    start = arr_s if arr_s is not None else (dep_s or 0)
                    events.append((start, end, name, seg_line, tracks, kind, heading,
                                   in_h[0] if in_h else None, out_line, links))
                    continue
                if p == 0:
                    heading = out_h
                    start = (dep_s if dep_s is not None else (arr_s or 0)) - 120
                    end = dep_s if dep_s is not None else start + 120
                    events.append((start, end, name, seg_line, tracks, "origin", heading,
                                   None, out_h[0], [(info, p)]))
                    continue
                heading = out_h
                if arr_s is None and dep_s is None:
                    events.append((0, 0, name, seg_line, tracks, "pass", heading,
                                   in_h[0], out_h[0], [(info, p)]))
                    continue
                kind = "hold" if "待ち" in str(note) and "通過（" not in str(note) else "stop"
                events.append((arr_s if arr_s is not None else dep_s,
                               dep_s if dep_s is not None else arr_s,
                               name, seg_line, tracks, kind, heading, in_h[0], out_h[0], [(info, p)]))

    events.sort(key=lambda e: (e[0], e[1]))
    occupancy = {}  # (駅名, 路線, 番線) -> [(開始, 終了)]
    adjusted = 0
    for start, end, name, seg_line, tracks, kind, heading, in_line, out_line, links in events:
        cands = _candidates(tracks, kind, heading, in_line, out_line)
        if not cands:
            continue
        chosen = None

        def fits(t, s0, e0):
            used = occupancy.get((name, seg_line, t["no"]), [])
            return all(e0 + _MARGIN_SEC <= s or s0 - _MARGIN_SEC >= e for s, e in used)

        if kind != "pass":
            for t in cands:
                if fits(t, start, end):
                    chosen = t
                    break
        if chosen is None and kind in ("turn", "term"):
            # 番線がすべて使用中なら、到着を少し遅らせて（場内停車）空くのを待つ。
            best = None
            for t in cands:
                used = occupancy.get((name, seg_line, t["no"]), [])
                busy = [e for s, e in used if s < end + _MARGIN_SEC and e > start - _MARGIN_SEC]
                if not busy:
                    continue
                delta = int(max(busy) + _MARGIN_SEC - start)
                new_end = end if kind == "turn" else end + delta
                # 折り返しは、遅れた到着のあとに最低2分は折り返し時間を残す
                if delta <= 0 or delta > MAX_ARRIVAL_DELAY_SEC or (kind == "turn" and start + delta + 120 > end):
                    continue
                if fits(t, start + delta, new_end) and (best is None or delta < best[0]):
                    best = (delta, t, new_end)
            if best is not None and _delay_arrival(links[0][0], links[0][1], best[0]):
                delta, chosen, end = best
                start += delta
                adjusted += 1
        if chosen is None:
            chosen = cands[0]
        if kind != "pass":
            occupancy.setdefault((name, seg_line, chosen["no"]), []).append((start, end))
        label = chosen["no"]
        for info, p in links:
            info["tracks"][p] = label
    return adjusted
