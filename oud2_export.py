# -*- coding: utf-8 -*-
"""
OuDiaSecond (.oud2) 形式でダイヤファイルを書き出す最小限のエクスポーター。

.oud2はOuDiaSecondという鉄道ダイヤ作成ソフト独自のテキスト形式で、公式の仕様書は
公開されていない。ユーザーから提供されたサンプルファイル（TK市ダイヤ.oud2 /
運転会作成_分割併合_.oud2）を解析し、以下の構造を確認したうえで実装している。

  FileType=OuDiaSecond.1.15
  Rosen.
    Rosenmei=<路線名>
    Eki. (駅の数だけ繰り返し)
      Ekimei=<駅名>
      ...
      EkiTrack2Cont.
        EkiTrack2. (ホーム線路の数だけ繰り返し)
          TrackName=<n番線>
          TrackRyakusyou=<n>
        .
      .
    .
    Ressyasyubetsu. (列車種別の数だけ繰り返し)
      Syubetsumei=<種別名>
      ...
    .
    Dia.
      DiaName=<ダイヤ名>
      Kudari.
        Ressya. (下り列車の数だけ繰り返し)
          Houkou=Kudari
          Syubetsu=<種別インデックス>
          EkiJikoku=<駅ごとの時刻を,区切りで並べたもの>
        .
      .
      Nobori.
        Ressya. (上り列車の数だけ繰り返し)
          ...
        .
      .
    .
  .
  FileTypeAppComment=...

EkiJikokuの1駅ぶんのエントリは以下のいずれか：
  - 空文字列: その列車はこの駅を通らない（経路の始点より前・終点より後、
    または該当種別がそもそもその駅に来ない「なし」扱い）
  - "1;<時刻>$<番線インデックス>"          … 起点駅（発のみ、停車）
  - "1;<時刻>/$<番線インデックス>"          … 終点駅（着のみ、停車）
  - "1;<着時刻>/<発時刻>$<番線インデックス>" … 中間駅で停車
  - "2$<番線インデックス>"                  … 通過（時刻は記録しない）

停車は常に先頭"1"、通過は常に先頭"2"という固定の記号が使われる
（方向や駅ごとに変わるものではないことを実データの解析で確認済み）。
時刻はH[H]MM[SS]形式（秒が0の場合は秒部分を省略）。

下り(Kudari)はEki.の宣言順（先頭の駅→末尾の駅）でエントリを並べ、
上り(Nobori)は逆順（末尾の駅→先頭の駅）でエントリを並べる
（実データを解析して確認した規則）。

OuDiaSecondの1つのRosen（路線）は駅が一直線に並ぶ構造しか表現できず、
分岐・合流のあるネットワーク全体を1ファイルに収めることはできない。
そのため、路線ごとに別々の.oud2ファイルを生成し、まとめてzipで渡す方式にしている。

列車の分割併合など、より高度な機能には対応していない。
"""

import io
import re
import zipfile

from stations_data import (
    STATIONS,
    RUN_TIMES_SEC,
    SERVICE_TYPES,
    CHIDORI_BRANCH_STATIONS,
    CHIDORI_BRANCH_RUN_TIMES_SEC,
    ITOI_LINE_STATIONS,
    ITOI_LINE_RUN_TIMES_SEC,
    ITOI_LINE_SERVICE_TYPES,
    ITOI_LINE_EXPRESS_RUN_TIMES_SEC,
    TOZAKA_MONORAIL_STATIONS,
    TOZAKA_MONORAIL_RUN_TIMES_SEC,
    TOZAKA_MONORAIL_SERVICE_TYPES,
    TOZAKA_MONORAIL_EXPRESS_STOPS,
    TOZAKA_MONORAIL_EXPRESS_RUN_TIMES_SEC,
    RAPID_LINE_STATIONS,
    RAPID_LINE_RUN_TIMES_SEC,
    RAPID_LINE_SERVICE_TYPES,
    RAPID_LINE_EXPRESS_RUN_TIMES_SEC,
    KANADA_LINE_STATIONS,
    KANADA_LINE_RUN_TIMES_SEC,
    KANADA_LINE_SERVICE_TYPES,
    KONISHITANI_LINE_STATIONS,
    KONISHITANI_LINE_RUN_TIMES_SEC,
    KONISHITANI_LINE_SERVICE_TYPES,
    KONISHITANI_LINE_EXPRESS_RUN_TIMES_SEC,
    BRT_SERVICE_TYPES,
    BRT2_SERVICE_TYPES,
    MOCHIKABE_BRT1_STATIONS,
    MOCHIKABE_BRT1_RUN_TIMES_SEC,
    MOCHIKABE_BRT2_STATIONS,
    MOCHIKABE_BRT2_RUN_TIMES_SEC,
    MOCHIKABE_BRT2_EXPRESS_RUN_TIMES_SEC,
    MOCHIKABE_BRT3_STATIONS,
    MOCHIKABE_BRT3_RUN_TIMES_SEC,
    NIJINOHARA_BRT1_STATIONS,
    NIJINOHARA_BRT1_RUN_TIMES_SEC,
    NIJINOHARA_BRT1_2_STATIONS,
    NIJINOHARA_BRT1_2_RUN_TIMES_SEC,
    NIJINOHARA_BRT1_4_STATIONS,
    NIJINOHARA_BRT1_4_RUN_TIMES_SEC,
    THROUGH_SERVICE_ORDER,
    THROUGH_SERVICE_ALIASES,
    service_color,
)

CRLF = "\r\n"

# 代表ダイヤ生成のデフォルト値
DEFAULT_START_SEC = 6 * 3600  # 6:00:00始発
DEFAULT_DWELL_SEC = 20        # 中間停車駅での停車時間（秒）

_SERVICE_COLORS = [
    "00000000", "000000FF", "0000FF00", "00FF0000",
    "00FF8000", "00808080", "00800080",
]


def _parse_track_count(facilities: str) -> int:
    """「2面4線」のような設備文字列からホーム線路の本数を取り出す。読み取れなければ2本とする。"""
    m = re.search(r"面(\d+)線", facilities or "")
    if m:
        return max(1, int(m.group(1)))
    return 2


def format_oud2_time(total_seconds) -> str:
    """0時からの経過秒を OuDiaSecond の時刻表記（H[H]MM[SS]）に変換する。"""
    total_seconds = int(round(total_seconds))
    h, rem = divmod(total_seconds, 3600)
    m, s = divmod(rem, 60)
    if s == 0:
        return f"{h}{m:02d}"
    return f"{h}{m:02d}{s:02d}"


def _station_track_labels(station: dict) -> list:
    """
    その駅のOuDiaの番線名リスト（番線の並び）。番線情報（TRACK_INFO）がある駅はそれに従い、
    ない駅は設備の線数から「1番線…N番線」にする。戻り値は表示名のリスト（例: ["1","2","通過線"]）。
    """
    try:
        from track_assign import _tracks_for
        data = _tracks_for(station["name"], station.get("seg_line"))
    except Exception:
        data = None
    if data:
        labels = []
        for t in data:
            if t["role"] != "other" and t["no"] not in labels:
                labels.append(t["no"])
        if labels:
            return labels
    return [str(i) for i in range(1, _parse_track_count(station.get("facilities", "")) + 1)]


def _track_display_name(label: str) -> str:
    return f"{label}番線" if str(label).isdigit() else str(label)


def _append_eki_blocks(lines: list, stations: list):
    for station in stations:
        labels = _station_track_labels(station)
        lines.append("Eki.")
        lines.append(f"Ekimei={station['name']}")
        lines.append("Ekijikokukeisiki=Jikokukeisiki_Hatsuchaku")
        lines.append("Ekikibo=Ekikibo_Ippan")
        lines.append("DownMain=1")
        lines.append("UpMain=2")
        lines.append("EkiTrack2Cont.")
        for label in labels:
            lines.append("EkiTrack2.")
            lines.append(f"TrackName={_track_display_name(label)}")
            lines.append(f"TrackRyakusyou={label}")
            lines.append(".")
        lines.append(".")
        lines.append(".")


def _oudia_color(rgb_hex: str) -> str:
    """#RRGGBB を OuDiaSecond の色表記（00BBGGRR）に変換する。"""
    h = rgb_hex.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"00{b}{g}{r}".upper()


def _append_ressyasyubetsu_blocks(lines: list, service_types: list):
    for i, name in enumerate(service_types):
        color = _oudia_color(service_color(name, i))
        lines.append("Ressyasyubetsu.")
        lines.append(f"Syubetsumei={name}")
        lines.append(f"Ryakusyou={name[:2]}")
        lines.append(f"JikokuhyouMojiColor={color}")
        lines.append("JikokuhyouFontIndex=0")
        lines.append("JikokuhyouBackColor=00FFFFFF")
        lines.append(f"DiagramSenColor={color}")
        lines.append("DiagramSenStyle=SenStyle_Jissen")
        lines.append("StopMarkDrawType=EStopMarkDrawType_DrawOnStop")
        lines.append(".")


def _station_platform_index(stations: list, station_idx: int, direction: str) -> int:
    """
    駅の設備（番線数）をもとに、方向ごとに使う番線インデックス（0始まり）を決める。
    下りは0番目、上りは2番線以上ある駅なら1番目、1線しかない駅は0番目を使う。
    """
    track_count = _parse_track_count(stations[station_idx].get("facilities", ""))
    if direction == "Kudari":
        return 0
    return 1 if track_count > 1 else 0


# 停車しない駅を「なし（経路に含まれない）」として扱う種別名。
# 各路線の「最も基本的な種別」（各駅停車・普通）はその性質上、停まらない駅には
# そもそも来ない（なし扱い）と考え、それ以外の種別（快速・急行など）は
# 物理的にはその駅を通るが停まらないだけなので「通過」として扱う。
NONE_INSTEAD_OF_PASS_SERVICES = {"各停", "普通"}


def _ekijikoku_field(stations: list, direction: str, stops: dict, service: str, tracks: dict = None) -> str:
    """
    stations: この路線の駅リスト（順序が物理的な並び順）
    stops: {駅インデックス(0-based, stationsの並び順): (着時刻sec or None, 発時刻sec or None)}
           通過する駅は (None, None) を、経路に含まれない駅はキー自体を省略する。
    service: 列車種別名。停まらない駅を「なし」にするか「通過」にするかの判定に使う。
    """
    n = len(stations)
    order = range(n) if direction == "Kudari" else range(n - 1, -1, -1)
    use_none = service in NONE_INSTEAD_OF_PASS_SERVICES

    entries = []
    for idx in order:
        if idx not in stops:
            entries.append("")
            continue
        arr, dep = stops[idx]
        platform = _station_platform_index(stations, idx, direction)
        if tracks and idx in tracks:
            labels = _station_track_labels(stations[idx])
            if tracks[idx] in labels:
                platform = labels.index(tracks[idx])
        if arr is None and dep is None:
            if use_none:
                entries.append("")  # 「なし」：この種別はそもそもこの駅に来ない扱い
            else:
                entries.append(f"2${platform}")  # 「通過」：先頭固定"2"、時刻なし
        elif arr is None and dep is not None:
            entries.append(f"1;{format_oud2_time(dep)}${platform}")  # 起点
        elif arr is not None and dep is None:
            entries.append(f"1;{format_oud2_time(arr)}/${platform}")  # 終点
        else:
            entries.append(
                f"1;{format_oud2_time(arr)}/{format_oud2_time(dep)}${platform}"
            )  # 中間停車
    return ",".join(entries)


def _append_ressya(
    lines: list, stations: list, direction: str, service_index: int,
    service_name: str, train_number: str, stops: dict, tracks: dict = None, ops: list = None,
):
    lines.append("Ressya.")
    lines.append(f"Houkou={direction}")
    lines.append(f"Syubetsu={service_index}")
    if train_number:
        lines.append(f"Ressyabangou={train_number}")
    lines.append(f"EkiJikoku={_ekijikoku_field(stations, direction, stops, service_name, tracks)}")
    for side, pos, value in (ops or []):  # 出区（B・運用番号つき）／入区（A）
        lines.append(f"Operation{pos}{side}={value}")
    lines.append(".")


def _append_dia_block(
    lines: list, stations: list, service_types: list, dia_name: str,
    kudari_trains: list, nobori_trains: list,
):
    lines.append("Dia.")
    lines.append(f"DiaName={dia_name}")
    lines.append("Kudari.")
    for t in kudari_trains:
        _append_ressya(
            lines, stations, "Kudari", t["service_index"], service_types[t["service_index"]],
            t.get("train_number", ""), t["stops"], t.get("tracks"), t.get("ops"),
        )
    lines.append(".")
    lines.append("Nobori.")
    for t in nobori_trains:
        _append_ressya(
            lines, stations, "Nobori", t["service_index"], service_types[t["service_index"]],
            t.get("train_number", ""), t["stops"], t.get("tracks"), t.get("ops"),
        )
    lines.append(".")
    lines.append(".")


def build_oud2_file(
    line_name: str, dia_name: str, stations: list, service_types: list,
    kudari_trains: list, nobori_trains: list,
) -> str:
    """
    stations: この路線の駅リスト（各要素は最低限 "name" キーを持つ辞書。"facilities"は任意）
    service_types: この路線の運行種別名のリスト
    kudari_trains / nobori_trains: [{"service_index": int, "train_number": str, "stops": {...}}]
    戻り値: UTF-8 BOM付き・CRLF改行の.oud2ファイル本文（文字列）
    """
    lines = [
        "FileType=OuDiaSecond.1.15",
        "Rosen.",
        f"Rosenmei={line_name}",
        "KudariDiaAlias=",
        "NoboriDiaAlias=",
    ]
    _append_eki_blocks(lines, stations)
    _append_ressyasyubetsu_blocks(lines, service_types)
    _append_dia_block(lines, stations, service_types, dia_name, kudari_trains, nobori_trains)
    lines.append(".")  # Rosen.を閉じる
    lines.append("FileTypeAppComment=Generated by 鉄道ダイヤ作成専門AI")
    return "\ufeff" + CRLF.join(lines) + CRLF


# 種別ごとの運転間隔（秒）。数字が小さいほど本数が多い。
DEFAULT_HEADWAY_SEC = {
    "各停": 8 * 60,
    "準急": 12 * 60,
    "快速": 15 * 60,
    "急行": 20 * 60,
    "快速急行": 30 * 60,
    "エアポート急行": 40 * 60,
    "区間急行": 20 * 60,
}
OPERATION_START_SEC = 6 * 3600   # 6:00 始発
OPERATION_END_SEC = 24 * 3600    # 24:00 まで運転


# 種別ごとの運転間隔（秒）のデフォルト値。数字が小さいほど本数が多い。
# 路線ごとに存在する種別だけが参照される。
DEFAULT_HEADWAY_SEC = {
    "各停": 8 * 60,
    "普通": 10 * 60,
    "準急": 12 * 60,
    "快速": 15 * 60,
    "急行": 20 * 60,
    "快速急行": 30 * 60,
    "エアポート急行": 40 * 60,
    "空港快速": 20 * 60,
    "区間急行": 20 * 60,
}
OPERATION_START_SEC = 6 * 3600   # 6:00 始発
OPERATION_END_SEC = 24 * 3600    # 24:00 まで運転


def _compute_stops_for_service(
    stations: list, run_times_sec: list, service: str, direction: str,
    start_sec: int, dwell_sec: int, express_times: dict = None, first_idx: int = 0,
    last_idx: int = None, terminals_stop: bool = False,
) -> dict:
    """
    指定した路線・種別・方向・始発時刻の列車1本ぶんの{駅インデックス: (着, 発)}を計算する。

    first_idx: 路線の途中の駅を始発（下り）／終着（上り）にする場合の、その駅のインデックス。
               0なら従来どおり路線の端から端まで走る。first_idxより手前の駅は経路に含めない。
    last_idx: 区間運転の終点（下り）／始点（上り）の駅インデックス。Noneなら路線の最後の駅まで。
    terminals_stop: Trueなら、区間の両端の駅は、その種別の停車駅でなくても停車扱いにする
                    （折り返しを行うため、両端では必ず停まる）。

    express_times: {(種別名, 停車駅A, 停車駅B): 秒} の形式で、AからBまでの直行所要時分を
                    個別指定できる（急行等が途中駅を通過して普通より速く走る場合に使う）。
                    指定がない区間は、各駅間の所要時分（run_times_sec）を素直に積み上げる。
    """
    express_times = express_times or {}
    n = len(stations)
    last = n - 1 if last_idx is None else last_idx
    seq = list(range(first_idx, last + 1)) if direction == "Kudari" else list(range(last, first_idx - 1, -1))

    stops = {}
    t = start_sec
    last_stop_pos = None
    for pos, idx in enumerate(seq):
        station = stations[idx]
        if pos > 0:
            prev_idx = seq[pos - 1]
            seg_index = min(idx, prev_idx)
            t += run_times_sec[seg_index]

        stops_here = service in station["stops"] or (terminals_stop and pos in (0, len(seq) - 1))
        if not stops_here:
            stops[idx] = (None, None)
            continue

        # 直前の停車駅からこの駅までの直行所要時分が個別指定されていれば、
        # 積み上げ計算のtを上書きする（急行等の通過運転を正しく反映するため）
        if last_stop_pos is not None and express_times:
            prev_idx2 = seq[last_stop_pos]
            key = (service, stations[prev_idx2]["name"], station["name"])
            if key not in express_times:  # 逆向き（上り）でも同じ直行所要時分を使う
                key = (service, station["name"], stations[prev_idx2]["name"])
            if key in express_times:
                prev_dep = stops[prev_idx2][1]
                t = prev_dep + express_times[key]

        if pos == 0:
            stops[idx] = (None, t)
        elif pos == len(seq) - 1:
            stops[idx] = (t, None)
        else:
            arr = t
            dep = t + dwell_sec
            stops[idx] = (arr, dep)
            t = dep
        last_stop_pos = pos

    return stops


# 同じ駅・同じ方向で、2本の列車の着（または始発の発）時刻がこの秒数より近いと
# 「同じ時間に何本も出る」状態とみなし、できるだけ避ける
MIN_SPACING_SEC = 90
ORIGIN_WEIGHT = 20  # 始発駅での重なりを避ける優先度
ORIGIN_GAP_SEC = 60          # 始発駅で同方向の列車の発車をあける最小間隔
ORIGIN_SHIFT_MAX_SEC = 120   # 重なりを避けるために始発を後ろへずらしてよい最大秒数


def _train_event_times(stops: dict) -> dict:
    """列車1本の {駅インデックス: その駅に着く（始発駅なら発つ）時刻} を返す。通過駅は除く。"""
    result = {}
    for idx, (arr, dep) in stops.items():
        x = arr if arr is not None else dep
        if x is not None:
            result[idx] = x
    return result


def _spacing_cost(placed: dict, candidate_trains: list):
    """
    すでに置いた列車（placed: {駅: ソート済み時刻リスト}）に候補の列車群を足したとき、
    近すぎる（MIN_SPACING_SEC未満）組の数と、最小間隔を返す。小さい数・大きい間隔ほど良い。
    """
    import bisect
    new = {}
    origins = set()
    for t in candidate_trains:
        for idx, (arr, dep) in t["stops"].items():
            x = arr if arr is not None else dep
            if x is None:
                continue
            new.setdefault(idx, []).append(x)
            if arr is None:
                origins.add(idx)

    # 始発駅（ホームから一斉に出るのが一番目立つ）の重なりは、途中駅より重く数える
    bad = 0
    min_gap = 10 ** 9
    for idx, times in new.items():
        weight = ORIGIN_WEIGHT if idx in origins else 1
        times.sort()
        existing = placed.get(idx)
        if not existing:
            continue
        for x in times:
            k = bisect.bisect_left(existing, x)
            for j in (k - 1, k):
                if 0 <= j < len(existing):
                    gap = abs(existing[j] - x)
                    min_gap = min(min_gap, gap)
                    if gap < MIN_SPACING_SEC:
                        bad += weight
    return bad, -min_gap


def _place_trains(placed: dict, trains: list):
    import bisect
    for t in trains:
        for idx, x in _train_event_times(t["stops"]).items():
            bisect.insort(placed.setdefault(idx, []), x)


def build_full_day_trains(
    stations: list,
    run_times_sec: list,
    service_types: list,
    express_times: dict = None,
    start_sec: int = OPERATION_START_SEC,
    end_sec: int = OPERATION_END_SEC,
    dwell_sec: int = DEFAULT_DWELL_SEC,
    headways: dict = None,
    one_way: bool = False,
    stagger: bool = True,
    active_services: set = None,
    first_idx: int = 0,
    seq_start: int = 1,
    placed_state: dict = None,
):
    """
    種別・方向ごとに、始発から終電まで運転間隔どおりに列車を並べた終日ダイヤを生成する。
    one_way=True の場合、逆方向（上り）の列車は作らない
    （一方通行の循環系統など、折り返しが存在しない経路向け）。

    stagger=True（既定）の場合、種別ごとの始発時刻を少しずつずらし、同じ駅から
    同じ方向へ複数の列車がほぼ同時に出る・着くことをできるだけ避ける。
    ずらし幅は各種別の運転間隔の範囲内（始発から最初の1本が出るまでの間）で、
    すでに置いた他の種別の列車と最も重ならない位置を種別ごとに選ぶ。
    """
    headways = headways or {}
    kudari_trains = []
    nobori_trains = []

    direction_of = {}
    if active_services is not None:
        # 指定された種別だけを走らせる（それ以外の種別の列車は作らない）
        headways = dict(headways)

    # 運転間隔の短い種別（本数の多い種別）から先に置き、あとの種別が空いている所へ入るようにする
    order = sorted(
        (i for i in range(len(service_types))
         if active_services is None or service_types[i] in active_services),
        key=lambda i: headways.get(service_types[i], DEFAULT_HEADWAY_SEC.get(service_types[i], 20 * 60)),
    )
    active_index = set(order)

    def make(service_index, service, direction, headway, first, prefix):
        trains = []
        seq = seq_start
        t = first
        while t < end_sec:
            stops = _compute_stops_for_service(
                stations, run_times_sec, service, direction, t, dwell_sec, express_times, first_idx
            )
            trains.append(
                {
                    "service_index": service_index,
                    "train_number": f"{service_index + 1}{prefix}{seq:03d}",
                    "stops": stops,
                    "start_sec": t,
                }
            )
            seq += 1
            t += headway
        return trains

    def spread_origin(bucket, headways_by_index):
        """
        種別ごとの位相をずらしても、運転間隔が違う種別どうしは一日のどこかで始発駅の発車が
        重なる。重なった列車だけを、始発時刻を後ろへ少しずらして（最大ORIGIN_SHIFT_MAX_SEC）
        始発駅の発車間隔をORIGIN_GAP_SEC以上あける。
        """
        if not bucket:
            return
        # 本数が多すぎて物理的に間隔をあけられない（過密ダイヤ等）ときは、あけられる範囲に緩める
        rate = sum(1.0 / h for h in headways_by_index.values() if h > 0)
        gap = ORIGIN_GAP_SEC
        if rate > 0:
            gap = min(gap, int(0.8 / rate))
        gap = max(gap, 10)

        last = None
        for t in sorted(bucket, key=lambda x: (x["start_sec"], -x["service_index"])):
            start = t["start_sec"]
            new_start = start if last is None else max(start, last + gap)
            if new_start - start > ORIGIN_SHIFT_MAX_SEC:
                new_start = start
            if new_start != start:
                t["stops"] = _compute_stops_for_service(
                    stations, run_times_sec, service_types[t["service_index"]],
                    direction_of[id(t)], new_start, dwell_sec, express_times, first_idx,
                )
                t["start_sec"] = new_start
            last = new_start

    for direction, prefix, bucket in (("Kudari", "0", kudari_trains), ("Nobori", "5", nobori_trains)):
        if direction == "Nobori" and one_way:
            continue
        placed = placed_state.setdefault(direction, {}) if placed_state is not None else {}
        for service_index in order:
            service = service_types[service_index]
            headway = headways.get(service, DEFAULT_HEADWAY_SEC.get(service, 20 * 60))

            best_trains = None
            if stagger and bucket is not None and placed:
                step = 10 if headway <= 600 else 20
                best_cost = None
                for offset in range(0, max(step, headway), step):
                    cand = make(service_index, service, direction, headway, start_sec + offset, prefix)
                    cost = _spacing_cost(placed, cand)
                    if best_cost is None or cost < best_cost:
                        best_cost, best_trains = cost, cand
            if best_trains is None:
                best_trains = make(service_index, service, direction, headway, start_sec, prefix)

            _place_trains(placed, best_trains)
            for t in best_trains:
                direction_of[id(t)] = direction
            bucket.extend(best_trains)

        if stagger:
            spread_origin(
                bucket,
                {i: headways.get(service_types[i], DEFAULT_HEADWAY_SEC.get(service_types[i], 20 * 60))
                 for i in active_index},
            )

    # 出力の並びは従来どおり、種別の定義順（service_index順）にそろえる
    kudari_trains.sort(key=lambda t: (t["service_index"], t["train_number"]))
    nobori_trains.sort(key=lambda t: (t["service_index"], t["train_number"]))
    return kudari_trains, nobori_trains


def _tozaka_stations_with_stops() -> list:
    """東阪モノレールは駅データに"stops"が無いため、ここで組み立てる。"""
    result = []
    for st in TOZAKA_MONORAIL_STATIONS:
        stops = list(TOZAKA_MONORAIL_SERVICE_TYPES) if st["name"] in TOZAKA_MONORAIL_EXPRESS_STOPS else ["普通"]
        result.append({**st, "stops": stops})
    return result


def _tozaka_express_times() -> dict:
    times = {}
    for i in range(len(TOZAKA_MONORAIL_EXPRESS_STOPS) - 1):
        a = TOZAKA_MONORAIL_EXPRESS_STOPS[i]
        b = TOZAKA_MONORAIL_EXPRESS_STOPS[i + 1]
        times[("空港快速", a, b)] = TOZAKA_MONORAIL_EXPRESS_RUN_TIMES_SEC[i]
    return times


def _chidori_stations_with_stops() -> list:
    """千鳥支線は運行種別が「普通」のみのため、全駅が停車駅になる。"""
    return [{**st, "stops": ["普通"]} for st in CHIDORI_BRANCH_STATIONS]


def _itoi_express_times() -> dict:
    times = {}
    for (a, b), sec in ITOI_LINE_EXPRESS_RUN_TIMES_SEC.items():
        times[("急行", a, b)] = sec
    return times


# 路線ごとの定義一覧。全路線分の.oud2を一括生成する際に使う。
LINE_DEFS = [
    {
        "key": "obakyu_main",
        "line_name": "尾羽急本線",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": STATIONS,
        "service_types": SERVICE_TYPES,
        "run_times_sec": RUN_TIMES_SEC,
        "express_times": {},
    },
    {
        "key": "chidori_branch",
        "line_name": "千鳥支線",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": _chidori_stations_with_stops(),
        "service_types": ["普通"],
        "run_times_sec": CHIDORI_BRANCH_RUN_TIMES_SEC,
        "express_times": {},
    },
    {
        "key": "itoi_line",
        "line_name": "井問線",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": ITOI_LINE_STATIONS,
        "service_types": ITOI_LINE_SERVICE_TYPES,
        "run_times_sec": ITOI_LINE_RUN_TIMES_SEC,
        "express_times": _itoi_express_times(),
    },
    {
        "key": "tozaka_monorail",
        "line_name": "東阪モノレール",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": _tozaka_stations_with_stops(),
        "service_types": TOZAKA_MONORAIL_SERVICE_TYPES,
        "run_times_sec": TOZAKA_MONORAIL_RUN_TIMES_SEC,
        "express_times": _tozaka_express_times(),
    },
    {
        "key": "rapid_line",
        "line_name": "尾羽急高速線",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": RAPID_LINE_STATIONS,
        "service_types": RAPID_LINE_SERVICE_TYPES,
        "run_times_sec": RAPID_LINE_RUN_TIMES_SEC,
        "express_times": RAPID_LINE_EXPRESS_RUN_TIMES_SEC,
    },
    {
        "key": "kanada_line",
        "line_name": "金田線",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": KANADA_LINE_STATIONS,
        "service_types": KANADA_LINE_SERVICE_TYPES,
        "run_times_sec": KANADA_LINE_RUN_TIMES_SEC,
        "express_times": {},
    },
    {
        "key": "konishitani_line",
        "line_name": "八原電鉄",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": KONISHITANI_LINE_STATIONS,
        "service_types": KONISHITANI_LINE_SERVICE_TYPES,
        "run_times_sec": KONISHITANI_LINE_RUN_TIMES_SEC,
        "express_times": KONISHITANI_LINE_EXPRESS_RUN_TIMES_SEC,
    },
    {
        "key": "mochikabe_brt1",
        "line_name": "餅壁BRT1",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": MOCHIKABE_BRT1_STATIONS,
        "service_types": BRT_SERVICE_TYPES,
        "run_times_sec": MOCHIKABE_BRT1_RUN_TIMES_SEC,
        "express_times": {},
    },
    {
        "key": "mochikabe_brt2",
        "line_name": "餅壁BRT2",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": MOCHIKABE_BRT2_STATIONS,
        "service_types": BRT2_SERVICE_TYPES,
        "run_times_sec": MOCHIKABE_BRT2_RUN_TIMES_SEC,
        "express_times": MOCHIKABE_BRT2_EXPRESS_RUN_TIMES_SEC,
    },
    {
        "key": "mochikabe_brt3",
        "line_name": "餅壁BRT3",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": MOCHIKABE_BRT3_STATIONS,
        "service_types": BRT_SERVICE_TYPES,
        "run_times_sec": MOCHIKABE_BRT3_RUN_TIMES_SEC,
        "express_times": {},
    },
    {
        "key": "aonami_brt1",
        "line_name": "虹の原BRT1",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": NIJINOHARA_BRT1_STATIONS,
        "service_types": ["BRT1"],
        "run_times_sec": NIJINOHARA_BRT1_RUN_TIMES_SEC,
        "express_times": {},
        "one_way": True,
    },
    {
        "key": "aonami_brt1_2",
        "line_name": "虹の原BRT1-2",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": NIJINOHARA_BRT1_2_STATIONS,
        "service_types": ["BRT1-2"],
        "run_times_sec": NIJINOHARA_BRT1_2_RUN_TIMES_SEC,
        "express_times": {},
        "one_way": True,
    },
    {
        "key": "aonami_brt1_4",
        "line_name": "虹の原BRT1-4",
        "dia_name": "AI生成 終日ダイヤ",
        "stations": NIJINOHARA_BRT1_4_STATIONS,
        "service_types": ["BRT1-4"],
        "run_times_sec": NIJINOHARA_BRT1_4_RUN_TIMES_SEC,
        "express_times": {},
        "one_way": True,
    },
]


# ---------------------------------------------------------------------------
# 直通運転（複数路線をまたぐダイヤ）
# ---------------------------------------------------------------------------
THROUGH_LINE_KEY = "through"


def _find_line_def(line_key: str):
    return next((d for d in LINE_DEFS if d["key"] == line_key), None)


def _line_service_for(unified: str, line_key: str):
    """
    統一種別名（各停・準急・快速・急行・快速急行）を、その路線での実際の種別名に直す。
    その路線に該当種別がなければ、より下位の種別、それも無ければ最下位の種別を使う。
    """
    if unified not in THROUGH_SERVICE_ORDER:
        return None
    pos = THROUGH_SERVICE_ORDER.index(unified)
    for name in reversed(THROUGH_SERVICE_ORDER[: pos + 1]):
        mapped = THROUGH_SERVICE_ALIASES.get(name, {}).get(line_key)
        if mapped:
            return mapped
    for name in THROUGH_SERVICE_ORDER:
        mapped = THROUGH_SERVICE_ALIASES.get(name, {}).get(line_key)
        if mapped:
            return mapped
    return None


def _unified_stops(station: dict, line_key: str) -> list:
    """その路線の駅データの停車種別を、統一種別名のリストに直す。"""
    stops = station.get("stops") or []
    return [u for u in THROUGH_SERVICE_ORDER if _line_service_for(u, line_key) in stops]


def normalize_service_name(name: str, service_types: list):
    """
    列車の種別名が、その路線の種別一覧に無い場合（例: 直通ダイヤで「普通」と書かれた）に、
    対応表から統一種別名を探して返す。見つからなければNone。
    """
    if name in service_types:
        return name
    for unified, mapping in THROUGH_SERVICE_ALIASES.items():
        if name in mapping.values() and unified in service_types:
            return unified
    return None


def _check_junction_rules(prev: dict, cur: dict):
    """
    路線どうしの接続で、物理的につながっていない乗り換えを弾く。
    ・井口では、井問線と尾羽急本線は「井口から安越方面」にしかつながっていない。
      井問線から（へ）尾羽原方面へは直通できない。
    prev/cur: {"line_key", "from", "to"}（prevのtoとcurのfromが接続駅）
    """
    junction = prev["to"]
    if junction == "井口" and {prev["line_key"], cur["line_key"]} == {"itoi_line", "obakyu_main"}:
        main = prev if prev["line_key"] == "obakyu_main" else cur
        other_end = main["from"] if main is prev else main["to"]
        main_names = [st["name"] for st in STATIONS]
        if main_names.index(other_end) < main_names.index("井口"):
            raise ValueError(
                "井問線と尾羽急本線は、井口から安越方面（尾羽原と反対側）にしかつながっていないため、"
                f"井問線から尾羽原方面（{other_end}）へは直通できません。"
                "井口から先は安越方面へ進む形にしてください（尾羽原は井口〜尾羽原の支線の列車で運転します）。"
            )


def _normalize_iguchi_route(route: list):
    """
    井口で井問線と尾羽急本線が「尾羽原側」でつながるrouteを、物理的に可能な形へ補正する。
      A) 井問線 → 井口 → 尾羽原方面: 井問線から来た列車は尾羽原へ行けないので、井口で終着とし、
         それ以降の区間は捨てる（次の運転は井口始発）。
      B) 尾羽原方面 → 井口 → 井問線: 尾羽原から井問線へは行けないので、尾羽原側の区間を捨て、
         井問線は井口始発とする。
    戻り値: (補正後のroute, 補正内容のメッセージのリスト)
    """
    resolved = []
    prev_to = None
    for seg in route:
        line_def = _find_line_def(seg.get("line_key"))
        if line_def is None:
            return route, []  # 路線キーの誤りは、この後の本処理でエラーにする
        names = [st["name"] for st in line_def["stations"]]
        frm = seg.get("from") or prev_to or names[0]
        if frm not in names:
            return route, []
        to = seg.get("to") or (names[-1] if names.index(frm) == 0 else names[0])
        resolved.append({"line_key": seg["line_key"], "from": frm, "to": to})
        prev_to = to

    main_names = [st["name"] for st in STATIONS]
    fixups = []
    out = []
    for seg in resolved:
        if out:
            prev = out[-1]
            if prev["to"] == "井口" and {prev["line_key"], seg["line_key"]} == {"itoi_line", "obakyu_main"}:
                main = prev if prev["line_key"] == "obakyu_main" else seg
                other = main["from"] if main is prev else main["to"]
                if other in main_names and main_names.index(other) < main_names.index("井口"):
                    if prev["line_key"] == "itoi_line":
                        fixups.append(
                            "井問線から来た列車は尾羽原へ行けないため、井口で終着にしました"
                            "（井口から先は井口始発の列車が安越方面へ出ます）。"
                        )
                        break
                    out = []
                    fixups.append(
                        "尾羽原から井問線へは直通できないため、井問線は井口始発にしました。"
                    )
        out.append(seg)
    return out, fixups


def build_through_line_def(route: list) -> dict:
    """
    複数路線を接続駅でつなげた「直通路線」を、LINE_DEFSの1要素と同じ形で組み立てる。

    route: [{"line_key": "obakyu_main", "from": "尾羽原", "to": "千鳥"},
            {"line_key": "rapid_line", "from": "千鳥", "to": "問屋町"},
            {"line_key": "itoi_line", "from": "問屋町", "to": "井口"}, ...]
      - 前の区間の「to」と次の区間の「from」は同じ駅（接続駅）にする。
      - from > to の順（その路線を逆向きに走る）も指定できる。
      - 同じ駅名が経路に2回出てくる場合（環状に1周して戻る等）は、別々の行として残す。
        停車時刻を割り当てるときは、経路の先に書いた方の行が優先される。
      - 接続駅の停車種別は、つなぐ両路線の和集合にする。
    """
    if not route:
        raise ValueError("route（路線の並び）が空です。")

    route, fixups = _normalize_iguchi_route(route)

    stations = []
    run_times = []
    express = {}
    line_names = []

    prev_to = None
    prev_seg = None
    for n, seg in enumerate(route, 1):
        line_key = seg.get("line_key")
        line_def = _find_line_def(line_key)
        if line_def is None:
            raise ValueError(f"route {n}番目: 路線キー「{line_key}」が見つかりません。")
        if not any(line_key in m for m in THROUGH_SERVICE_ALIASES.values()):
            raise ValueError(f"route {n}番目: 路線「{line_def['line_name']}」は直通ダイヤに対応していません。")

        names = [st["name"] for st in line_def["stations"]]
        frm = seg.get("from") or prev_to or names[0]
        to = seg.get("to") or (names[-1] if names.index(frm) == 0 else names[0])
        for label, nm in (("from", frm), ("to", to)):
            if nm not in names:
                raise ValueError(
                    f"route {n}番目: 駅「{nm}」は{line_def['line_name']}にありません（{label}）。"
                )
        if prev_to is not None and frm != prev_to:
            raise ValueError(
                f"route {n}番目: 前の区間の終点「{prev_to}」と、この区間の始点「{frm}」が一致しません。"
            )

        i, j = names.index(frm), names.index(to)
        if i == j:
            raise ValueError(f"route {n}番目: 始点と終点が同じ駅「{frm}」です。")

        this_seg = {"line_key": line_key, "from": frm, "to": to}
        if prev_seg is not None:
            try:
                _check_junction_rules(prev_seg, this_seg)
            except ValueError as e:
                raise ValueError(f"route {n}番目: {e}") from None
        prev_seg = this_seg
        forward = i < j
        idxs = list(range(i, j + 1)) if forward else list(range(i, j - 1, -1))
        times = (list(line_def["run_times_sec"][i:j]) if forward
                 else list(reversed(line_def["run_times_sec"][j:i])))

        seg_stations = []
        for k in idxs:
            st = line_def["stations"][k]
            seg_stations.append(
                {
                    "name": st["name"],
                    "facilities": st.get("facilities", ""),
                    "stops": _unified_stops(st, line_key),
                    "notes": st.get("notes", ""),
                    # この駅に着くまでの区間（1つ前の駅→この駅）の路線と、その路線の並び順に沿っているか
                    "seg_line": line_key,
                    "seg_fwd": forward,
                }
            )

        if stations:
            # 接続駅: 停車種別は両路線の和集合。設備情報は先に書いた路線のものを使う。
            junction = stations[-1]
            junction["stops"] = [u for u in THROUGH_SERVICE_ORDER
                                 if u in junction["stops"] or u in seg_stations[0]["stops"]]
            seg_stations = seg_stations[1:]
        stations.extend(seg_stations)
        run_times.extend(times)

        # 区間の途中を通過する種別用の直行所要時分（両向きに登録する）
        seg_names = {st["name"] for st in line_def["stations"][min(i, j): max(i, j) + 1]}
        for key, sec in (line_def.get("express_times") or {}).items():
            service, a, b = key
            if a not in seg_names or b not in seg_names:
                continue
            for unified in THROUGH_SERVICE_ORDER:
                if _line_service_for(unified, line_key) == service:
                    express[(unified, a, b)] = sec
                    express[(unified, b, a)] = sec

        line_names.append(line_def["line_name"])
        prev_to = to

    service_types = [u for u in THROUGH_SERVICE_ORDER if any(u in st["stops"] for st in stations)]
    return {
        "key": THROUGH_LINE_KEY,
        "line_name": f"{stations[0]['name']}〜{stations[-1]['name']}（{'・'.join(dict.fromkeys(line_names))}直通）",
        "dia_name": "AI生成 直通ダイヤ",
        "stations": stations,
        "service_types": service_types,
        "run_times_sec": run_times,
        "express_times": express,
        "fixups": fixups,
    }


def resolve_line_def(custom_dia: dict) -> dict:
    """
    チャットで作られたダイヤ（DIA_JSON）が対象とする路線の定義を返す。
    "route"（路線の並び）があれば複数路線を直通でつなげた路線、なければ"line_key"の路線。
    """
    route = custom_dia.get("route")
    if route:
        return build_through_line_def(route)
    line_key = custom_dia.get("line_key")
    line_def = _find_line_def(line_key)
    if line_def is None:
        raise ValueError(
            f"路線キー「{line_key}」が見つかりません。"
            "複数路線をまたぐ場合は\"route\"を指定してください。"
        )
    return line_def


def build_oud2_for_line(line_def: dict, headway_sec: int = None) -> bytes:
    """
    LINE_DEFSの1路線ぶんの定義から、終日ダイヤの.oud2ファイルをバイト列で返す。
    headway_secを指定すると、全種別の運転間隔をその秒数に統一する
    （「過密ダイヤ」のように、本数を機械的に増やしたい場合に使う）。
    """
    headways = None
    if headway_sec:
        headways = {name: headway_sec for name in line_def["service_types"]}
    kudari_trains, nobori_trains = build_full_day_trains(
        stations=line_def["stations"],
        run_times_sec=line_def["run_times_sec"],
        service_types=line_def["service_types"],
        express_times=line_def.get("express_times"),
        one_way=line_def.get("one_way", False),
        headways=headways,
    )
    text = build_oud2_file(
        line_def["line_name"], line_def["dia_name"],
        line_def["stations"], line_def["service_types"],
        kudari_trains, nobori_trains,
    )
    return text.encode("utf-8")


# 「過密ダイヤ」のデフォルト運転間隔（秒）。実在の過密路線に近い、2分間隔。
DENSE_HEADWAY_SEC = 120


def build_dense_oud2(line_key: str = "obakyu_main", headway_sec: int = DENSE_HEADWAY_SEC) -> bytes:
    """指定した路線の、全種別を短い運転間隔（デフォルト2分）に揃えた過密ダイヤの.oud2を返す。"""
    line_def = next((d for d in LINE_DEFS if d["key"] == line_key), None)
    if line_def is None:
        raise ValueError(f"路線キー「{line_key}」が見つかりません。")
    return build_oud2_for_line(line_def, headway_sec=headway_sec)


def build_sample_oud2(line_name: str = "尾羽急本線", dia_name: str = "AI生成 終日ダイヤ") -> bytes:
    """尾羽急本線単体の終日ダイヤの.oud2ファイルをバイト列で返す（後方互換用）。"""
    line_def = next(d for d in LINE_DEFS if d["key"] == "obakyu_main")
    return build_oud2_for_line(line_def)


def build_all_lines_zip() -> bytes:
    """全路線ぶんの終日ダイヤ.oud2ファイルを1つのzipにまとめてバイト列で返す。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for line_def in LINE_DEFS:
            data = build_oud2_for_line(line_def)
            zf.writestr(f"{line_def['key']}.oud2", data)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# チャットでユーザーが実際に依頼したダイヤ（Gemini出力のDIA_JSON）から.oud2を組み立てる
# ---------------------------------------------------------------------------
def _match_station_indices(stations: list, train: dict, direction: str) -> list:
    """
    train["stops"]に並ぶ駅名を、stations上の物理インデックスへ順に対応付ける。
    同じ駅名が複数回登場する路線（循環系統など）でも、進行方向に沿って
    単調に増加（Kudari）・減少（Nobori）する形でインデックスを選ぶ。
    """
    name_to_indices = {}
    for idx, st in enumerate(stations):
        name_to_indices.setdefault(st["name"], []).append(idx)

    matched = []
    last_idx = None
    for stop in train["stops"]:
        name = stop.get("station", "")
        candidates = name_to_indices.get(name)
        if not candidates:
            raise ValueError(f"駅「{name}」がこの路線のデータに見つかりません。")

        if last_idx is None:
            chosen = candidates[0] if direction == "Kudari" else candidates[-1]
        elif direction == "Kudari":
            later = [c for c in candidates if c > last_idx]
            chosen = min(later) if later else min(candidates)
        else:
            earlier = [c for c in candidates if c < last_idx]
            chosen = max(earlier) if earlier else max(candidates)

        matched.append(chosen)
        last_idx = chosen
    return matched


def _parse_time_to_sec(value):
    """"H:MM" または "H:MM:SS" 形式の文字列を0時からの経過秒に変換する。Noneはそのまま返す。"""
    if value is None:
        return None
    parts = str(value).strip().split(":")
    if len(parts) == 2:
        h, m, s = parts[0], parts[1], "0"
    elif len(parts) == 3:
        h, m, s = parts
    else:
        raise ValueError(f"時刻の形式が不正です: {value!r}")
    return int(h) * 3600 + int(m) * 60 + int(s)


# ---------------------------------------------------------------------------
# 編成（運転士）の数を指定して、折り返しまで時刻が合うダイヤを作る
# ---------------------------------------------------------------------------
DEFAULT_TURNBACK_SEC = 5 * 60
DUTY_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _apportion(count: int, weights: list) -> list:
    """countを重みに比例して配る（count>=種別数なら各種別に最低1つ）。"""
    m = len(weights)
    if count < m:
        return [1] * count + [0] * (m - count)
    alloc = [1] * m
    rest = count - m
    total = float(sum(weights))
    quotas = [rest * w / total for w in weights]
    base = [int(q) for q in quotas]
    alloc = [a + b for a, b in zip(alloc, base)]
    left = count - sum(alloc)
    for i in sorted(range(m), key=lambda i: quotas[i] - base[i], reverse=True)[:left]:
        alloc[i] += 1
    return alloc


def _allocate_services(group: dict, line_def: dict, first_idx: int, last_idx: int, hint: list = None) -> list:
    """編成ごとの種別名のリスト（長さ=編成数）を決める。"""
    count = int(group.get("count") or 0)
    types = line_def["service_types"]
    services = group.get("services")
    if services:
        alloc = []
        for name, c in services.items():
            real = normalize_service_name(name, types)
            if real is not None:
                alloc += [real] * int(c)
        if alloc:
            while len(alloc) < count:
                alloc.append(alloc[len(alloc) % len(alloc)])
            return alloc[:count]

    stations = line_def["stations"][first_idx: last_idx + 1]
    candidates = hint or types
    usable = [t for t in candidates if sum(1 for st in stations if t in st["stops"]) >= 2] or list(candidates)
    if not hint:
        # 種別の指定がなければ、停車駅が最も多い種別（各停）と最も少ない種別（最速）を先頭に、
        # 間の種別を加えた最大4種別にする。速度差のある種別が混ざるので待避も発生する。
        cnt = {t: sum(1 for st in stations if t in st["stops"]) for t in usable}
        srt = sorted(usable, key=lambda t: (-cnt[t], types.index(t)))
        if len(srt) > 2:
            mid = srt[1:-1]
            c = (len(mid) - 1) / 2.0
            mid = sorted(mid, key=lambda t: abs(mid.index(t) - c))
            srt = [srt[0], srt[-1]] + mid  # 各停・最速・間の種別…と全種別を使う
        usable = srt
    weights = [2] + [1] * (len(usable) - 1)  # 先頭（各停・普通）は他の種別より多めにする
    result = []
    for name, c in zip(usable, _apportion(count, weights)):
        result += [name] * c
    return result


import re as _re

REFUGE_HOLD_MARGIN_SEC = 40   # 優等列車が出たあと、待避した列車が出るまでの秒数
REFUGE_MAX_HOLD_SEC = 600     # 1回の待避で止めてよい最大秒数
REFUGE_WINDOW_SEC = 900       # この秒数以内に追いつかれそうな列車だけ待避の対象にする


def _refuge_stations(line_def: dict) -> dict:
    """
    待避ができる駅の {駅インデックス: {待避できる方向}} を、駅データ（設備の説明）から読み取る。
      ・「尾羽原方面に待避（退避）線あり」→ 尾羽原方面（上り）の列車だけ待避できる
      ・「両方面に待避線あり」「通過線あり」「中2線は停車専用」「尾羽急本線と同じ構造」、または4線以上
        → 上り・下りの両方で待避できる
      ・それ以外（2線・3線など）は待避できない
    """
    result = {}
    both = {"Kudari", "Nobori"}
    for i, st in enumerate(line_def["stations"]):
        fac = str(st.get("facilities") or "")
        mm = _re.search(r"([^\s（）()、・]+)方面に(?:待避|退避)線", fac)
        if mm:
            names = [x["name"] for x in line_def["stations"]]
            tgt = mm.group(1)
            if tgt in names:
                j = names.index(tgt)
                if j < i:
                    result[i] = {"Nobori"}
                    continue
                if j > i:
                    result[i] = {"Kudari"}
                    continue
        m = _re.search(r"(\d+)線", fac)
        lines = int(m.group(1)) if m else 0
        if (lines >= 4 or "両方面に待避線" in fac or "両方面に退避線" in fac or "通過線" in fac
                or "停車専用" in fac or "同じ構造" in fac):
            result[i] = set(both)
    return result


def _train_timeline(stops: dict, direction: str, run_times: list) -> dict:
    """{駅: [着, 発]}。通過駅は前後の停車駅の時刻から駅間所要時分で按分した通過時刻を入れる。"""
    idxs = sorted(stops, reverse=(direction == "Nobori"))
    known = []
    for pos, i in enumerate(idxs):
        arr, dep = stops[i]
        if arr is not None or dep is not None:
            known.append((pos, arr if arr is not None else dep, dep if dep is not None else arr))
    tl = {}
    for (p1, _a1, d1), (p2, a2, _d2) in zip(known, known[1:]):
        segs = [run_times[min(idxs[k], idxs[k + 1])] for k in range(p1, p2)]
        total = float(sum(segs)) or 1.0
        acc = 0.0
        for k in range(p1 + 1, p2):
            acc += segs[k - 1 - p1]
            t = d1 + (a2 - d1) * acc / total
            tl[idxs[k]] = [t, t]
    for pos, a, d in known:
        tl[idxs[pos]] = [a, d]
    return tl


def _shift_train(train: dict, delta: int, from_idx=None, direction: str = "Kudari"):
    """from_idxより先（進行方向）の駅の時刻をdelta秒遅らせる。from_idx=Noneなら全体。"""
    order = sorted(train["stops"], reverse=(direction == "Nobori"))
    started = from_idx is None
    for i in order:
        if not started:
            if i == from_idx:
                started = True
            continue
        arr, dep = train["stops"][i]
        train["stops"][i] = (None if arr is None else arr + delta, None if dep is None else dep + delta)
    if from_idx is None and "start_sec" in train:
        train["start_sec"] += delta


def _train_first_last(train: dict, direction: str):
    order = sorted([i for i, v in train["stops"].items() if v != (None, None)], reverse=(direction == "Nobori"))
    return order[0], order[-1]


def _apply_refuge(kudari: list, nobori: list, line_def: dict) -> int:
    """
    待避を反映する。各停・準急などが、4線以上などの待避ができる駅で、後ろから来る
    優等列車（停車駅の少ない列車）に追い越されるとき、その駅で優等列車を先に行かせてから発車する。
    待避で遅れた分は、その列車以降の時刻と、同じ運用の次の列車（折り返し）にも反映する。
    戻り値: 待避させた回数。
    """
    refuge = _refuge_stations(line_def)
    if not refuge:
        return 0
    run_times = line_def["run_times_sec"]
    count = 0
    by_dir = {"Kudari": kudari, "Nobori": nobori}

    for _ in range(300):
        changed = False
        for direction, trains in by_dir.items():
            if len(trains) < 2:
                continue
            tls = {id(t): _train_timeline(t["stops"], direction, run_times) for t in trains}
            nstops = {id(t): sum(1 for v in t["stops"].values() if v != (None, None)) for t in trains}
            for s in sorted(trains, key=lambda t: t.get("start_sec", 0)):
                done = False
                tl_s = tls[id(s)]
                order_s = sorted(s["stops"], reverse=(direction == "Nobori"))
                for i in order_s[1:-1]:
                    arr_s, dep_s = s["stops"][i]
                    if direction not in refuge.get(i, ()) or arr_s is None or dep_s is None:
                        continue
                    for f in trains:
                        if f is s:
                            continue
                        # 2本が共通して走る区間での停車駅数を比べる（走る区間の長さの違いで
                        # 同じ種別どうしが待避し合わないように）
                        lo = max(min(s["stops"]), min(f["stops"]))
                        hi = min(max(s["stops"]), max(f["stops"]))
                        if lo >= hi:
                            continue
                        n_s = sum(1 for k, v in s["stops"].items() if lo <= k <= hi and v != (None, None))
                        n_f = sum(1 for k, v in f["stops"].items() if lo <= k <= hi and v != (None, None))
                        if n_f >= n_s:
                            continue
                        tl_f = tls[id(f)]
                        if i not in tl_f:
                            continue
                        f_arr, f_dep = tl_f[i]
                        if f_arr < arr_s - 20 or f_arr - arr_s > REFUGE_WINDOW_SEC:
                            continue
                        after = [k for k in order_s if (k > i if direction == "Kudari" else k < i)]
                        nxt = next((k for k in after if direction in refuge.get(k, ()) and k in tl_f), None)
                        if nxt is None:
                            nxt = next((k for k in reversed(after) if k in tl_f), None)
                        if nxt is None:
                            continue
                        if tl_f[nxt][0] >= tl_s[nxt][0] + 30:
                            continue  # fは次の待避駅までに追いつかない
                        new_dep = int(f_dep + REFUGE_HOLD_MARGIN_SEC)
                        delta = new_dep - dep_s
                        if delta <= 0 or delta > REFUGE_MAX_HOLD_SEC:
                            continue
                        _shift_train(s, delta, from_idx=i, direction=direction)
                        s["stops"][i] = (arr_s, dep_s + delta)
                        count += 1
                        changed = done = True
                        break
                    if done:
                        break
                if done:
                    # 時刻が変わったので、この列車の通過時刻を取り直して次の列車へ
                    tls[id(s)] = _train_timeline(s["stops"], direction, run_times)
        # 同じ運用の次の列車（折り返し）が、遅れた到着より前に出ないようにする
        chains = {}
        for direction, trains in by_dir.items():
            for t in trains:
                if t.get("duty"):
                    chains.setdefault(t["duty"], []).append((direction, t))
        for duty, items in chains.items():
            items.sort(key=lambda x: x[1].get("start_sec", 0))
            for (d1, a), (d2, b) in zip(items, items[1:]):
                _f1, l1 = _train_first_last(a, d1)
                f2, _l2 = _train_first_last(b, d2)
                arr_end = a["stops"][l1][0]
                dep_start = b["stops"][f2][1]
                if arr_end is None or dep_start is None:
                    continue
                need = arr_end + int(b.get("turn_sec", 60))
                if dep_start < need:
                    _shift_train(b, need - dep_start, None, d2)
                    changed = True
        if not changed:
            break
    return count


def _turn_candidates(line_def: dict) -> list:
    """途中で折り返せる駅（設備の説明に「折り返し可能」とあり、「行わない」とは書かれていない駅）。"""
    out = []
    n = len(line_def["stations"])
    for i, st in enumerate(line_def["stations"]):
        fac = str(st.get("facilities") or "") + str(st.get("notes") or "")
        if 0 < i < n - 1 and "折り返し可能" in fac and "折り返しは行わない" not in fac:
            out.append(i)
    return out


def _auto_groups(groups: list, generate_spec: dict, line_def: dict, end_idx=None) -> list:
    """
    区間も種別も指定されていない編成グループ（count3以上）を、全区間を走る編成と
    途中折り返し（区間運転）の編成に自動で分ける。generateの"short_turn": falseで無効。
    """
    if generate_spec.get("short_turn", True) is False:
        return groups
    cands = _turn_candidates(line_def)
    names = [st["name"] for st in line_def["stations"]]
    n = len(names)
    if not cands:
        return groups
    out = []
    for g in groups:
        if (not isinstance(g, dict) or g.get("section") or g.get("services") or g.get("loop")
                or int(g.get("count") or 0) < 3):
            out.append(g)
            continue
        count = int(g["count"])
        n_short = max(1, int(round(count * 0.4)))
        full = dict(g, count=count - n_short)
        out.append(full)
        for k in range(n_short):
            if k % 2 == 0:
                tgt = end_idx if end_idx is not None else int(n * 0.6)
                c = min(cands, key=lambda i: abs(i - tgt))
                out.append({"count": 1, "section": {"from": names[0], "to": names[c]}})
            else:
                c = min(cands, key=lambda i: abs(i - int(n * 0.4)))
                out.append({"count": 1, "section": {"from": names[c], "to": names[-1]}})
    return out


def _apply_end_station(kudari: list, nobori: list, line_def: dict, end_idx: int, end_sec: int, tol_sec: int):
    """各編成の最後の列車を、指定駅（end_idx）に終着させる（到着が end_sec±tol_sec に入る列車で打ち切る）。"""
    by_duty = {}
    for direction, trains in (("Kudari", kudari), ("Nobori", nobori)):
        for t in trains:
            by_duty.setdefault(t.get("duty"), []).append((direction, t))
    for duty, items in by_duty.items():
        if not duty:
            continue
        items.sort(key=lambda x: x[1].get("start_sec", 0))
        reach = []
        for pos, (d, t) in enumerate(items):
            v = t["stops"].get(end_idx)
            if v and v[0] is not None:
                reach.append((pos, v[0]))
        if not reach:
            continue
        inwin = [r for r in reach if end_sec - tol_sec <= r[1] <= end_sec + tol_sec]
        if inwin:
            pos = min(inwin, key=lambda r: abs(r[1] - end_sec))[0]
        else:
            early = [r for r in reach if r[1] <= end_sec + tol_sec]
            if not early:
                continue
            pos = early[-1][0]
        for k, (d, t) in enumerate(items):
            if k > pos:
                (kudari if d == "Kudari" else nobori).remove(t)
            elif k == pos:
                for i in list(t["stops"]):
                    if (i > end_idx) if d == "Kudari" else (i < end_idx):
                        del t["stops"][i]
                t["stops"][end_idx] = (t["stops"][end_idx][0], None)


def _expand_formations(generate_spec: dict, line_def: dict, start_sec: int, end_sec: int, dwell_sec: int):
    """
    "formations"（編成数の指定）から、各編成が始発駅→終着駅→折り返し→始発駅…と往復を繰り返す
    列車を作る。1編成＝1運用番号で、折り返しの時刻（到着＋折り返し時間＝次の発車）が必ず合う。
    戻り値: (kudari_trains, nobori_trains)。各列車に"duty"（運用番号）が入る。

    formationsは次のいずれか:
      10                                    … 編成数だけ（全区間・種別は自動で割り振り）
      {"count": 10, "services": {...}, "turnback_min": 5, "section": {"from": "A", "to": "C"}}
      [上のグループ, ...]                    … 区間や種別の違う編成を混ぜる（countの合計が編成数）
    """
    spec = generate_spec["formations"]
    groups = [{"count": spec}] if isinstance(spec, int) else ([spec] if isinstance(spec, dict) else list(spec))
    if not groups:
        raise ValueError("formationsが空です。")

    stations = line_def["stations"]
    names = [st["name"] for st in stations]
    run_times = line_def["run_times_sec"]
    express = line_def.get("express_times")
    letters = generate_spec.get("duty_letters") or DUTY_LETTERS
    # 「16:30前後」のような指定は±15分（end_tolerance_minで変更可）。終了は主要駅で。
    limit_sec = end_sec + int(float(generate_spec.get("end_tolerance_min", 15)) * 60)
    major = {
        i for i, st in enumerate(stations)
        if "急行" in st["stops"] or "快速急行" in st["stops"]
    }
    hint_services = None
    hm = generate_spec.get("headway_min")
    if hm:
        hint_services = [r for r in (normalize_service_name(k, line_def["service_types"]) for k in hm) if r]
        if len(hint_services) < 2:
            hint_services = None  # 種別が1つだけ書かれていても、指定（services）がなければ種別は自動で混ぜる
    end_idx = None
    end_name = generate_spec.get("end_station")
    if end_name:
        hits = [i for i, x in enumerate(names) if x == end_name]
        if not hits:
            raise ValueError(f"end_station: 駅「{end_name}」がこの経路にありません。")
        end_idx = hits[0]
    start_names_spec = generate_spec.get("start_stations") or []
    if isinstance(start_names_spec, str):
        start_names_spec = [start_names_spec]
    for nm in start_names_spec:
        if nm not in names:
            raise ValueError(f"start_stations: 駅「{nm}」がこの経路にありません。")
    start_counter = [0]

    kudari_all, nobori_all = [], []
    placed_state = {"Kudari": {}, "Nobori": {}}
    duty_no = 0

    for group in groups:
        count = int(group.get("count") or 0)
        if count < 1:
            raise ValueError("formationsのcountは1以上にしてください。")
        section = group.get("section") or {}
        def find_station(key, default_last):
            nm = section.get(key)
            nth = section.get(key + "_nth")  # 同じ駅名が複数回出る経路で、何回目の駅か（1始まり）
            if not nm:
                return None
            hits = [i for i, x in enumerate(names) if x == nm]
            if not hits:
                raise ValueError(f"formations: 駅「{nm}」がこの経路にありません。")
            if nth:
                if int(nth) > len(hits):
                    raise ValueError(f"formations: 駅「{nm}」は経路に{len(hits)}回しか出てきません。")
                return hits[int(nth) - 1]
            return hits[-1] if default_last else hits[0]

        if group.get("loop"):
            # 環状（周回）運転: 始発駅から出て経路の最後（環状なら出発した駅に戻る）まで走り、
            # 折り返さずに、また同じ向きに周回を続ける編成
            lap_idx = names.index(names[-1])
            if lap_idx == len(names) - 1:
                raise ValueError("formations: loopは、経路の最後の駅が途中にも出てくる環状の経路でだけ使えます。")
            start_names = group.get("start") or [names[0]]
            if isinstance(start_names, str):
                start_names = [start_names]
            for nm in start_names:
                if nm not in names:
                    raise ValueError(f"formations: 駅「{nm}」がこの経路にありません。")
            last_idx = len(names) - 1
            loop_turn = int(round(float(group.get("turnback_min", 1)) * 60))
            window = int(float(generate_spec.get("start_by_min", 15)) * 60)
            service_list = _allocate_services(group, line_def, 0, last_idx, hint_services)
            # 同じ種別が続かないように並べ替える
            buckets = {}
            for nm in service_list:
                buckets.setdefault(nm, []).append(nm)
            mixed = []
            while any(buckets.values()):
                for nm in list(buckets):
                    if buckets[nm]:
                        mixed.append(buckets[nm].pop())
            service_list = mixed

            def make_loop(service, fidx, t0):
                events = []
                t, fi = t0, fidx
                guard = 0
                while t < end_sec and guard < 40:
                    stops_ = _compute_stops_for_service(
                        stations, run_times, service, "Kudari", t, dwell_sec, express,
                        fi, last_idx, terminals_stop=True,
                    )
                    if stops_[last_idx][0] > limit_sec:
                        # 終了時刻（前後の許容を含む）までに周回し終えられないときは、
                        # 間に合う最後の主要駅（急行・快速急行が停まる駅）で運転を終える
                        cut = None
                        for m_idx in range(last_idx - 1, fi, -1):
                            if m_idx not in major:
                                continue
                            tr = _compute_stops_for_service(
                                stations, run_times, service, "Kudari", t, dwell_sec, express,
                                fi, m_idx, terminals_stop=True,
                            )
                            if tr[m_idx][0] <= limit_sec:
                                cut = tr
                                break
                        if cut is not None:
                            events.append((t, fi, cut))
                        break
                    events.append((t, fi, stops_))
                    t = stops_[last_idx][0] + loop_turn
                    fi = lap_idx
                    guard += 1
                return events

            n_loop = len(service_list)
            for i, service in enumerate(service_list):
                fidx = names.index(start_names[i % len(start_names)])
                base = start_sec + int(window * i / max(1, n_loop))
                best, best_cost = None, None
                for delta in range(-60, 61, 20):
                    t0 = min(max(start_sec, base + delta), start_sec + window)
                    ev = make_loop(service, fidx, t0)
                    cand = [{"stops": e[2]} for e in ev]
                    c = _spacing_cost(placed_state["Kudari"], cand) if placed_state["Kudari"] else (0, 0)
                    if best_cost is None or c < best_cost:
                        best_cost, best = c, ev
                _place_trains(placed_state["Kudari"], [{"stops": e[2]} for e in best])
                duty_no += 1
                duty = f"{duty_no:02d}{letters[(duty_no - 1) % len(letters)]}"
                for seq, (t, fi, stops_) in enumerate(best, start=1):
                    kudari_all.append({
                        "service_index": line_def["service_types"].index(service),
                        "train_number": f"{duty}-{seq:02d}",
                        "stops": stops_, "start_sec": t, "duty": duty, "turn_sec": loop_turn,
                    })
            continue

        f_i = find_station("from", False)
        t_i = find_station("to", True)
        if t_i is not None and not section.get("to_nth"):
            # 同じ駅名が複数回出る環状の経路では、始点より後ろで最初に出てくる駅を終点にする
            after = [i for i, x in enumerate(names) if x == section["to"] and i > (f_i or 0)]
            if after:
                t_i = after[0]
        first_idx = 0 if f_i is None else f_i
        last_idx = len(names) - 1 if t_i is None else t_i
        if first_idx >= last_idx:
            raise ValueError("formations: 区間の始点が終点より前になるようにしてください。")
        turnback = int(round(float(group.get("turnback_min", DEFAULT_TURNBACK_SEC / 60)) * 60))
        cycle_target = int(round(float(group["cycle_min"]) * 60)) if group.get("cycle_min") else None
        start_by = generate_spec.get("start_by_min")
        window = int(float(start_by) * 60) if start_by else None

        service_per_formation = _allocate_services(group, line_def, first_idx, last_idx, hint_services)
        # 種別ごとに編成をまとめる（編成の多い種別を先に置く）
        by_service = {}
        for name in service_per_formation:
            by_service[name] = by_service.get(name, 0) + 1
        order = sorted(by_service, key=lambda n: (-by_service[n], line_def["service_types"].index(n)))

        def compute(service, direction, t, fo=None, lo=None):
            return _compute_stops_for_service(
                stations, run_times, service, direction, t, dwell_sec, express,
                first_idx if fo is None else fo, last_idx if lo is None else lo, terminals_stop=True,
            )

        use_starts = bool(start_names_spec) and not section.get("from")
        short_rate = float(generate_spec.get("short_turn_rate", 0.1)) if generate_spec.get("short_turn", True) is not False else 0.0
        inner_cands = [c for c in _turn_candidates(line_def) if first_idx < c < last_idx]
        use_seq = bool(window) and short_rate > 0 and bool(inner_cands) and not cycle_target
        period = max(2, int(round(1.0 / short_rate))) if short_rate > 0 else 0

        group_trains = []  # (duty_no, service, [(direction, start), ...] を後で作る)
        formation_plans = []
        for service in order:
            k = by_service[service]
            t_down = compute(service, "Kudari", 0)[last_idx][0]
            t_up = compute(service, "Nobori", 0)[first_idx][0]
            tb = turnback
            if cycle_target and cycle_target > t_down + t_up + 2 * 60:
                tb = (cycle_target - t_down - t_up) // 2  # 運転間隔（1周の時間）を指定された値に合わせる
            cycle = t_down + tb + t_up + tb

            base_cnt = start_counter[0]
            if use_starts:
                start_counter[0] += k

            def make(delta):
                plans = []
                for j in range(k):
                    fo = None
                    off = 0
                    if use_starts:
                        sn = start_names_spec[(base_cnt + j) % len(start_names_spec)]
                        si = names.index(sn)
                        if first_idx < si < last_idx:
                            fo = si
                            off = compute(service, "Kudari", 0)[si][1] or 0
                    if window:
                        # 全列車が始発から出るのを、運転開始から window 秒以内に収める
                        d0 = start_sec + delta + int(j * window / k)
                        m_lo = 0
                    else:
                        d0 = start_sec + delta + int(j * cycle / k)
                        m_lo = -3
                    events = []
                    if use_seq:
                        # 1本ずつ順に作る。全線を走る列車のうち約10%（short_turn_rate）は途中の折り返し可能駅で
                        # 折り返し、その編成の次の列車は折り返した駅から出発して、また全線を走る。
                        t = d0
                        direction, lo_, hi_ = "Kudari", (fo if fo is not None else first_idx), last_idx
                        n_trip = 0
                        while t < end_sec and n_trip < 60:
                            full = (lo_ == first_idx and hi_ == last_idx)
                            if full and n_trip >= 1 and (j * 3 + n_trip * 7 + base_cnt * 2) % period == 0:
                                c = inner_cands[(j + n_trip) % len(inner_cands)]
                                if direction == "Kudari":
                                    hi_ = c
                                else:
                                    lo_ = c
                            st_ = compute(service, direction, t, lo_, hi_)
                            arr_ = st_[hi_ if direction == "Kudari" else lo_][0]
                            if end_idx is None and arr_ > limit_sec:
                                break
                            events.append((direction, t, lo_, hi_))
                            t = arr_ + tb
                            if direction == "Kudari":
                                direction, lo_, hi_ = "Nobori", first_idx, hi_
                            else:
                                direction, lo_, hi_ = "Kudari", lo_, last_idx
                            n_trip += 1
                        plans.append(events)
                        continue
                    if fo is not None:
                        d0 -= off  # 途中駅始発の編成は、始発駅を出た場合の時刻に直して周期を合わせる
                    for m in range(m_lo, int((end_sec - start_sec) / cycle) + 3):
                        ta = d0 + m * cycle
                        tc = d0 + t_down + tb + m * cycle
                        ok_len = (lambda x, ln: x < end_sec) if end_idx is not None else (lambda x, ln: x + ln <= limit_sec)
                        if fo is not None and m == 0:
                            events.append(("Kudari", ta + off, fo, last_idx))
                        elif start_sec <= ta < end_sec and ok_len(ta, t_down):
                            events.append(("Kudari", ta, first_idx, last_idx))
                        if start_sec <= tc < end_sec and ok_len(tc, t_up):
                            events.append(("Nobori", tc, first_idx, last_idx))
                    events.sort(key=lambda e: e[1])
                    plans.append(events)
                return plans

            def trains_of(plans):
                out = {"Kudari": [], "Nobori": []}
                for events in plans:
                    for direction, t, fo_, lo_ in events:
                        out[direction].append({"stops": compute(service, direction, t, fo_, lo_)})
                return out

            best_plans, best_cost = None, None
            step = 20
            span = int(window / k) if window else int(cycle / k)
            for delta in range(0, max(step, span), step):
                plans = make(delta)
                cand = trains_of(plans)
                c1 = _spacing_cost(placed_state["Kudari"], cand["Kudari"]) if placed_state["Kudari"] else (0, 0)
                c2 = _spacing_cost(placed_state["Nobori"], cand["Nobori"]) if placed_state["Nobori"] else (0, 0)
                cost = (c1[0] + c2[0], max(c1[1], c2[1]))
                if best_cost is None or cost < best_cost:
                    best_cost, best_plans = cost, plans
                if best_cost == (0, 0) and not placed_state["Kudari"]:
                    break
            for events in best_plans:
                formation_plans.append((service, events, tb))
            chosen = trains_of(best_plans)
            _place_trains(placed_state["Kudari"], chosen["Kudari"])
            _place_trains(placed_state["Nobori"], chosen["Nobori"])

        for service, events, tb_used in formation_plans:
            duty_no += 1
            duty = f"{duty_no:02d}{letters[(duty_no - 1) % len(letters)]}"
            service_index = line_def["service_types"].index(service)
            for seq, (direction, t, fo_, lo_) in enumerate(events, start=1):
                train = {
                    "service_index": service_index,
                    "train_number": f"{duty}-{seq:02d}",
                    "stops": compute(service, direction, t, fo_, lo_),
                    "start_sec": t,
                    "duty": duty,
                    "turn_sec": tb_used,
                }
                (kudari_all if direction == "Kudari" else nobori_all).append(train)

    if end_idx is not None:
        _apply_end_station(kudari_all, nobori_all, line_def, end_idx, end_sec,
                           int(float(generate_spec.get("end_tolerance_min", 15)) * 60))
    if generate_spec.get("refuge", True):
        _apply_refuge(kudari_all, nobori_all, line_def)
    # 待避で遅れて終了時刻の許容（±）を超える列車は、間に合う最後の主要駅で運転を終える
    for direction, trains in (("Kudari", kudari_all), ("Nobori", nobori_all)):
        for t in list(trains):
            order = sorted([i for i, v in t["stops"].items() if v != (None, None)],
                           reverse=(direction == "Nobori"))
            last_arr = t["stops"][order[-1]][0]
            if last_arr is None or last_arr <= limit_sec:
                continue
            keep = None
            for i in reversed(order[1:-1]):
                arr = t["stops"][i][0]
                if arr is not None and arr <= limit_sec and (i in major):
                    keep = i
                    break
            if keep is None:
                trains.remove(t)
                continue
            for i in list(t["stops"]):
                if (i > keep) if direction == "Kudari" else (i < keep):
                    del t["stops"][i]
            t["stops"][keep] = (t["stops"][keep][0], None)
    return kudari_all, nobori_all


def _headways_from_min(headway_min: dict, line_def: dict):
    """{種別名: 分} を {その路線の種別名: 秒} に直す。戻り値: (headways, 走らせる種別の集合)"""
    headways = {}
    for name, mins in (headway_min or {}).items():
        # 直通ダイヤでは「普通」など路線ごとの呼び名で書かれても、その路線の種別名に直す
        real = normalize_service_name(name, line_def["service_types"])
        if real is not None:
            headways[real] = int(round(float(mins) * 60))
    return headways, (set(headways) if headways else None)


def expand_generate_spec(generate_spec: dict, line_def: dict):
    """
    "generate"仕様（start_hour/end_hour/headway_min/dwell_sec）から、build_full_day_trainsを
    使って実際の列車一覧を機械的に生成する。Geminiに全列車を手で書かせる代わりに、
    「条件」だけをJSONで渡してもらい、本数が多いダイヤもこちら側で確実に生成するための仕組み。

    "origins"（始発駅ごとの運転間隔）を指定すると、始発駅の違う列車をまとめて作れる:
      "origins": [{"station": "尾羽原", "headway_min": {"各停": 17}},
                  {"station": "井口", "headway_min": {"各停": 8, "急行": 20}}]
    下りはその駅から終点まで、上りは終点からその駅まで走る（同じ駅名が経路に2回あれば最初の方）。
    戻り値: (kudari_trains, nobori_trains)（いずれも内部形式のリスト）
    """
    start_sec = int(float(generate_spec.get("start_hour", 6)) * 3600)
    end_sec = int(float(generate_spec.get("end_hour", 24)) * 3600)
    dwell_sec = int(generate_spec.get("dwell_sec", DEFAULT_DWELL_SEC))

    if generate_spec.get("formations"):
        # 編成（運転士）の数を指定された場合は、折り返しまで合う編成運用のダイヤを作る
        return _expand_formations(generate_spec, line_def, start_sec, end_sec, dwell_sec)

    common = dict(
        stations=line_def["stations"],
        run_times_sec=line_def["run_times_sec"],
        service_types=line_def["service_types"],
        express_times=line_def.get("express_times"),
        start_sec=start_sec,
        end_sec=end_sec,
        dwell_sec=dwell_sec,
        one_way=line_def.get("one_way", False),
    )

    origins = generate_spec.get("origins")
    if not origins:
        headways, active = _headways_from_min(generate_spec.get("headway_min"), line_def)
        k, n = build_full_day_trains(headways=headways or None, active_services=active, **common)
        if generate_spec.get("refuge", True):
            _apply_refuge(k, n, line_def)
        return k, n

    names = [st["name"] for st in line_def["stations"]]
    kudari_all, nobori_all = [], []
    placed_state = {}  # 始発駅が違う列車どうしでも、時刻が重ならないよう共有する
    for o_no, origin in enumerate(origins):
        station = origin.get("station")
        if station not in names:
            raise ValueError(f"origins: 駅「{station}」がこの経路にありません。")
        first_idx = names.index(station)
        if first_idx >= len(names) - 1:
            raise ValueError(f"origins: 駅「{station}」は終点のため始発駅にできません。")
        headways, active = _headways_from_min(
            origin.get("headway_min") or generate_spec.get("headway_min"), line_def
        )
        k, n = build_full_day_trains(
            headways=headways or None, active_services=active,
            first_idx=first_idx, seq_start=1 + o_no * 100, placed_state=placed_state, **common,
        )
        kudari_all.extend(k)
        nobori_all.extend(n)
    if generate_spec.get("refuge", True):
        _apply_refuge(kudari_all, nobori_all, line_def)
    return kudari_all, nobori_all


def expand_custom_dia(custom_dia: dict):
    """
    チャットで作られたダイヤ（DIA_JSON）を、路線定義と内部形式の列車一覧に展開する。
    "generate"があれば条件から機械的に、"trains"があれば書かれた列車をそのまま使う。
    戻り値: (line_def, kudari_trains, nobori_trains)
    列車の辞書には、"trains"形式で"duty"（運用番号）が書かれていれば"duty"も入る。
    """
    line_def = resolve_line_def(custom_dia)

    stations = line_def["stations"]
    service_types = line_def["service_types"]

    if custom_dia.get("generate"):
        kudari_trains, nobori_trains = expand_generate_spec(custom_dia["generate"], line_def)
        return line_def, kudari_trains, nobori_trains

    kudari_trains = []
    nobori_trains = []

    for train in custom_dia.get("trains", []):
        direction = train.get("direction") if train.get("direction") in ("Kudari", "Nobori") else "Kudari"
        service_name = normalize_service_name(train.get("service"), service_types)
        service_index = service_types.index(service_name) if service_name in service_types else 0

        indices = _match_station_indices(stations, train, direction)
        if not indices:
            continue

        stops = {idx: (None, None) for idx in range(min(indices), max(indices) + 1)}
        for pos, idx in enumerate(indices):
            stop = train["stops"][pos]
            stops[idx] = (
                _parse_time_to_sec(stop.get("arrival")), _parse_time_to_sec(stop.get("departure"))
            )

        entry = {
            "service_index": service_index,
            "train_number": str(train.get("train_number") or ""),
            "stops": stops,
        }
        duty = str(train.get("duty") or "").strip()
        if duty:
            entry["duty"] = duty
        (kudari_trains if direction == "Kudari" else nobori_trains).append(entry)

    return line_def, kudari_trains, nobori_trains


# ---------------------------------------------------------------------------
# 本数が少なすぎるダイヤを、終日の条件ダイヤ（generate）に自動で広げる
# ---------------------------------------------------------------------------
SMALL_DIA_MAX_TRAINS = 14  # これ以下の本数で、本数の指定もないときは「少なすぎる」とみなす
_EXPLICIT_COUNT_RE = _re.compile(r"([0-9０-９]+|[一二三四五六七八九十]+)\s*(本|列車|編成|人|運用)|数本|サンプル|試し|例として")
_TIME_WORDS = ("朝", "夕", "夜", "昼", "午前", "午後", "ラッシュ", "深夜", "早朝")
_HOUR_RANGE_RE = _re.compile(r"(\d{1,2})\s*時(?:[0-9０-９]*分?)?\s*(?:から|〜|-|~|～)\s*(\d{1,2})\s*時")
_DEFAULT_HEADWAYS_MIN = [8, 15, 20, 30, 40]


def densify_small_dia(data: dict, user_text: str = "") -> dict:
    """
    Geminiが「個別の列車を数本だけ」並べて返してきたとき、ユーザーが本数を指定していなければ、
    終日（時間帯の指定があればその時間帯）の運転間隔ベースの"generate"に置き換えて返す。
    置き換えたときは data["auto_expanded"] = 元の列車数 を入れる。置き換えないときは data をそのまま返す。
    """
    try:
        if not isinstance(data, dict) or data.get("generate") or not data.get("trains"):
            return data
        trains = data["trains"]
        if len(trains) > SMALL_DIA_MAX_TRAINS:
            return data
        if any(str(t.get("duty") or "").strip() for t in trains if isinstance(t, dict)):
            return data  # 編成（運用）指定のダイヤは、そのまま使う
        if _EXPLICIT_COUNT_RE.search(user_text or ""):
            return data  # 「3本だけ」など、本数を指定されている

        line_def = resolve_line_def(data)
        types = line_def["service_types"]

        start_h, end_h = 5, 24
        m = _HOUR_RANGE_RE.search(user_text or "")
        if m and 0 <= int(m.group(1)) < 24 and 0 < int(m.group(2)) <= 24 and int(m.group(1)) < int(m.group(2)):
            start_h, end_h = int(m.group(1)), int(m.group(2))
        elif any(w in (user_text or "") for w in _TIME_WORDS):
            secs = []
            for t in trains:
                for st in t.get("stops", []):
                    for k in ("arrival", "departure"):
                        v = _parse_time_to_sec(st.get(k))
                        if v is not None:
                            secs.append(v)
            if secs:
                start_h = max(0, int(min(secs) // 3600))
                end_h = min(24, int(max(secs) // 3600) + 2)

        headways = {}
        for i, name in enumerate(types):
            headways[name] = _DEFAULT_HEADWAYS_MIN[min(i, len(_DEFAULT_HEADWAYS_MIN) - 1)]
        if len(types) == 1:
            headways[types[0]] = 10

        new = {k: v for k, v in data.items() if k != "trains"}
        new["generate"] = {"start_hour": start_h, "end_hour": end_h, "headway_min": headways}
        new["auto_expanded"] = len(trains)
        return new
    except Exception:
        return data


def _attach_tracks(line_def: dict, kudari_trains: list, nobori_trains: list) -> None:
    """運転表と同じ番線の割り当てを、各列車の "tracks"（{駅index: 番線名}）として付ける。失敗しても何もしない。"""
    try:
        from diagram_export import (
            _infos_from_internal_trains, _annotate_refuge_notes, assign_formations, _annotate_tracks_safe,
        )
        infos = _infos_from_internal_trains(line_def, kudari_trains, nobori_trains)
        try:
            _annotate_refuge_notes(line_def, infos)
        except Exception:
            pass
        formations = assign_formations(infos)
        _annotate_tracks_safe(line_def, formations)
    except Exception as e:  # noqa: BLE001
        print(f"[tracks] oud2の番線の割り当てをスキップしました: {type(e).__name__}: {e}", flush=True)


def summarize_required_formations(custom_dia: dict):
    """
    終日ダイヤなど、本数の多いダイヤに必要な電車（編成）の数を数える。
    折り返しでつながる列車を1編成（運用）にまとめ、その数を返す。
    戻り値: {"formations": 編成数, "trains": 全列車数, "kudari": 下り本数, "nobori": 上り本数,
            "max_trips": 1編成が走る最大の列車数, "avg_trips": 平均, "first": 最初の出区秒, "last": 最後の入区秒}
    数えられなければ None。
    """
    try:
        from diagram_export import _infos_from_internal_trains, assign_formations
        line_def, kudari, nobori = expand_custom_dia(custom_dia)
        infos = _infos_from_internal_trains(line_def, kudari, nobori)
        if not infos:
            return None
        formations = assign_formations(infos)
        trips = [len(f) for f in formations]
        starts = [i["origin_time"] for i in infos if i.get("origin_time") is not None]
        ends = [i["terminus_time"] for i in infos if i.get("terminus_time") is not None]
        return {
            "formations": len(formations), "trains": len(infos),
            "kudari": len(kudari), "nobori": len(nobori),
            "max_trips": max(trips), "avg_trips": sum(trips) / len(trips),
            "first": min(starts) if starts else None, "last": max(ends) if ends else None,
            "line_name": line_def["line_name"],
        }
    except Exception as e:  # noqa: BLE001
        print(f"[formations] 必要編成数を数えられませんでした: {type(e).__name__}: {e}", flush=True)
        return None


def build_oud2_from_custom_dia(custom_dia: dict) -> bytes:
    """
    チャットでユーザーが実際に依頼して作られたダイヤ（Geminiが出力したDIA_JSON）から
    .oud2ファイルを組み立てる。LINE_DEFSに定義済みの路線のみ対応。

    custom_diaが"generate"（始発・終電・運転間隔などの条件）を持つ場合は、
    build_full_day_trainsで機械的に大量の列車を展開する。
    "trains"（個別の列車リスト）を持つ場合は、その内容をそのまま使う。
    """
    line_def, kudari_trains, nobori_trains = expand_custom_dia(custom_dia)
    _attach_tracks(line_def, kudari_trains, nobori_trains)
    dia_name = custom_dia.get("dia_name") or "お願いしたダイヤ"
    text = build_oud2_file(
        line_def["line_name"], dia_name, line_def["stations"], line_def["service_types"],
        kudari_trains, nobori_trains,
    )
    return text.encode("utf-8")
