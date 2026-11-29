# -*- coding: utf-8 -*-
"""
尾羽急本線 路線データ
- 駅情報（設備・停車種別）
- 駅間所要時分（秒）
このファイルはAI（Gemini）にダイヤ作成の前提条件として渡すコンテキストとしても使用する。
"""

# 運行種別（優等度が高い順ではなく、路線図の凡例順）
SERVICE_TYPES = [
    "各停",
    "準急",
    "快速",
    "急行",
    "快速急行",
    "エアポート急行",
    "区間急行",
]

ALL_STOP = SERVICE_TYPES  # 「全種別停車」用のショートカット

# 駅データ（路線順）
# code: 駅ナンバリング（参考値）
# name: 駅名
# facilities: ホーム・線路の設備に関する情報
# stops: 停車する種別のリスト
# notes: 特記事項（折り返し可否、留置線、車庫、季節停車など）
STATIONS = [
    {
        "code": "OB01",
        "name": "尾羽原",
        "facilities": "2面2線（中線は留置線）",
        "stops": ALL_STOP,
        "notes": "路線の起点かつ主要駅。この先（西側）へは進めない。",
    },
    {
        "code": "OB02",
        "name": "井口",
        "facilities": "2面4線（両方面に待避線あり）",
        "stops": [s for s in ALL_STOP if s not in ("快速急行", "エアポート急行")],
        "notes": "快速急行・エアポート急行は通過。",
    },
    {
        "code": "OB03",
        "name": "梅郷",
        "facilities": "2面2線",
        "stops": ["各停"],
        "notes": "",
    },
    {
        "code": "OB04",
        "name": "雲中",
        "facilities": "1面2線（島式ホーム）",
        "stops": ["各停", "準急", "快速"],
        "notes": "",
    },
    {
        "code": "OB05",
        "name": "安越",
        "facilities": "2面4線（両方面へ折り返し可能）",
        "stops": [s for s in ALL_STOP if s != "快速急行"],
        "notes": "快速急行のみ通過。",
    },
    {
        "code": "OB05-1",
        "name": "十川",
        "facilities": "2面2線",
        "stops": ["各停"],
        "notes": "",
    },
    {
        "code": "OB06",
        "name": "千峰",
        "facilities": "2面3線（尾羽原方面に退避線あり）",
        "stops": ["各停", "準急"],
        "notes": "希望がない限り折り返しは行わない。",
    },
    {
        "code": "OB07",
        "name": "南雲谷",
        "facilities": "1面4線（中2線は停車専用）",
        "stops": ["各停"],
        "notes": "千峰との間に留置線あり（南雲谷から留置線まで30秒）。",
    },
    {
        "code": "OB08",
        "name": "雲谷",
        "facilities": "2面3線（尾羽原方面に退避線あり）",
        "stops": ["各停", "準急", "快速", "急行"],
        "notes": "両方面へ折り返し可能。",
    },
    {
        "code": "OB09",
        "name": "長峰",
        "facilities": "2面2線",
        "stops": ["各停", "準急", "快速"],
        "notes": "",
    },
    {
        "code": "OB09-1",
        "name": "西高徳",
        "facilities": "2面2線",
        "stops": ["各停", "快速"],
        "notes": "",
    },
    {
        "code": "OB10",
        "name": "高徳",
        "facilities": "2面4線（両方面へ折り返し可能）",
        "stops": ALL_STOP,
        "notes": "高徳〜明神前間に車庫あり。高徳発車後15秒で入庫可能。",
    },
    {
        "code": "OB11",
        "name": "明神前",
        "facilities": "2面2線",
        "stops": ["各停", "快速", "区間急行"],
        "notes": "",
    },
    {
        "code": "OB12",
        "name": "舞子台",
        "facilities": "2面2線",
        "stops": ["各停", "準急", "快速", "区間急行"],
        "notes": "夏季は急行が臨時停車（区間急行は通年停車）。",
    },
    {
        "code": "OB13",
        "name": "紀田",
        "facilities": "6面10線（両方面へ折り返し可能）",
        "stops": ALL_STOP,
        "notes": "",
    },
    {
        "code": "OB13-1",
        "name": "穂",
        "facilities": "2面2線",
        "stops": ["各停", "快速", "区間急行"],
        "notes": "瀬舞方面へ20秒で車両基地入庫可能だが、要望がない限り使用しない。",
    },
    {
        "code": "OB14",
        "name": "瀬舞",
        "facilities": "2面2線",
        "stops": ["各停", "快速", "区間急行"],
        "notes": "",
    },
    {
        "code": "OB15",
        "name": "余美",
        "facilities": "2面2線",
        "stops": ["各停", "快速", "区間急行"],
        "notes": "",
    },
    {
        "code": "OB16",
        "name": "千鳥",
        "facilities": "2面4線（0番線は尾羽原方面へは行けない、4番線は尾羽原方面からの折り返し用）",
        "stops": ALL_STOP,
        "notes": "井問線と直通運転を行う。",
    },
]

# 駅間所要時分（秒）。STATIONS の並び順に対応する隣接区間のリスト。
# 例: RUN_TIMES[0] は STATIONS[0]（尾羽原）-> STATIONS[1]（井口）の所要時分
RUN_TIMES_SEC = [
    100,  # 尾羽原-井口
    60,   # 井口-梅郷
    40,   # 梅郷-雲中
    70,   # 雲中-安越
    90,   # 安越-十川
    90,   # 十川-千峰
    80,   # 千峰-南雲谷
    120,  # 南雲谷-雲谷
    90,   # 雲谷-長峰
    90,   # 長峰-西高徳
    90,   # 西高徳-高徳
    130,  # 高徳-明神前
    90,   # 明神前-舞子台
    80,   # 舞子台-紀田
    80,   # 紀田-穂
    60,   # 穂-瀬舞
    70,   # 瀬舞-余美
    60,   # 余美-千鳥
]

# ---------------------------------------------------------------------------
# 千鳥支線（本郷 - 千鳥、全線単線）
# ---------------------------------------------------------------------------
CHIDORI_BRANCH_STATIONS = [
    {"name": "本郷", "facilities": "2面4線（千鳥支線へは1・4番線からのみ入線可能）", "notes": "井問線と接続。"},
    {"name": "本郷神宮前", "facilities": "1面2線（すれ違い可能）", "notes": ""},
    {"name": "千鳥山道", "facilities": "1面1線", "notes": ""},
    {"name": "奥千鳥", "facilities": "1面2線（片方は千鳥方面からの折り返し用）", "notes": ""},
    {"name": "南千鳥", "facilities": "2面2線（すれ違い可能）", "notes": "問屋町方面への連絡線あり。"},
    {"name": "千鳥", "facilities": "2面4線（0番線は尾羽原方面へは行けない、4番線は尾羽原方面からの折り返し用）", "notes": "尾羽急本線・井問線と接続。"},
]

CHIDORI_BRANCH_RUN_TIMES_SEC = [
    140,  # 本郷-本郷神宮前
    110,  # 本郷神宮前-千鳥山道
    115,  # 千鳥山道-奥千鳥
    80,   # 奥千鳥-南千鳥
    110,  # 南千鳥-千鳥
]

CHIDORI_BRANCH_NOTES = "全線単線。運行種別は普通（各駅停車）のみ。"

# ---------------------------------------------------------------------------
# 井問線（いといせん、井口 - 千鳥）
# ---------------------------------------------------------------------------
ITOI_LINE_SERVICE_TYPES = ["普通", "快速", "急行"]

ITOI_LINE_STATIONS = [
    {
        "name": "井口",
        "facilities": "尾羽急本線と同じ構造（本線の副本線から井問線へ、井問線から来ると副本線に出る）",
        "stops": ITOI_LINE_SERVICE_TYPES,
        "notes": "尾羽急本線と接続。井問線と本線は井口から安越方面にしかつながっていない（井問線から尾羽原方面へは行けない）。",
    },
    {"name": "上井口", "facilities": "2面2線", "stops": ["普通"], "notes": ""},
    {"name": "参田町", "facilities": "2面2線", "stops": ["普通", "快速"], "notes": ""},
    {
        "name": "東本郷",
        "facilities": "2面2線",
        "stops": ["普通"],
        "notes": "普通のうち一部は通過（全便停車ではない）。",
    },
    {
        "name": "本郷",
        "facilities": "2面4線（副本線から千鳥支線へ入線可能）",
        "stops": ITOI_LINE_SERVICE_TYPES,
        "notes": "千鳥支線と接続。",
    },
    {
        "name": "西問屋町",
        "facilities": "1面2線",
        "stops": ["普通"],
        "notes": "普通のうち一部は通過（全便停車ではない）。",
    },
    {
        "name": "問屋町",
        "facilities": "2面4線（中2線は通過線）",
        "stops": ["普通", "快速"],
        "notes": "南千鳥方面（千鳥支線）への連絡線あり。",
    },
    {
        "name": "千鳥",
        "facilities": "2面4線（0番線は尾羽原方面へは行けない、4番線は尾羽原方面からの折り返し用）",
        "stops": ITOI_LINE_SERVICE_TYPES,
        "notes": "尾羽急本線・千鳥支線と接続。",
    },
]

ITOI_LINE_RUN_TIMES_SEC = [
    120,  # 井口-上井口
    80,   # 上井口-参田町
    80,   # 参田町-東本郷
    60,   # 東本郷-本郷
    80,   # 本郷-西問屋町
    110,  # 西問屋町-問屋町
    110,  # 問屋町-千鳥
]

# 急行は東本郷・西問屋町などを通過するため、区間ごとの直行所要時分が別途定義されている
ITOI_LINE_EXPRESS_RUN_TIMES_SEC = {
    ("井口", "本郷"): 210,
    ("本郷", "千鳥"): 300,
}

ITOI_LINE_NOTES = (
    "井問線は複線（千鳥〜問屋町間は複々線、問屋町〜井口間は複線）。"
    "本郷から千鳥支線へ、千鳥から尾羽急本線へ直通運転が可能。"
    "井口では本線の安越方面にだけつながっており、井問線から尾羽原方面へは直通できない"
    "（井口から先は安越方面へ進む）。"
    "南千鳥〜問屋町間の連絡線の所要時分は「千鳥〜南千鳥」+「千鳥〜問屋町」-20秒で算出する"
    "（この連絡線でつながっている）。"
    "停車パターン: 普通は各駅停車（東本郷・西問屋町は一部列車のみ停車）、"
    "快速は井口・参田町・本郷・問屋町・千鳥の順に停車、"
    "急行は井口・本郷・千鳥の順に停車。"
)

# ---------------------------------------------------------------------------
# 東阪モノレール（山樺町 - 今台空港、尾羽急本線・井問線とは接続しない独立路線）
# ---------------------------------------------------------------------------
TOZAKA_MONORAIL_SERVICE_TYPES = ["普通", "空港快速"]

TOZAKA_MONORAIL_STATIONS = [
    {"name": "山樺町", "facilities": "2面1線（浜松町駅のような構造）", "notes": ""},
    {"name": "ジオスクエア", "facilities": "2面2線", "notes": ""},
    {"name": "皿具養鶏場前", "facilities": "2面2線", "notes": ""},
    {
        "name": "朱雀島",
        "facilities": "2面4線",
        "notes": (
            "山樺町側に朱雀車庫があり、山樺町からの電車が空港方面へ折り返し可能。"
            "出庫にかかる時間は30秒。途中駅で待避が可能なのは朱雀島のみ。"
        ),
    },
    {"name": "流通センター", "facilities": "2面2線", "notes": ""},
    {"name": "みやこ橋", "facilities": "2面2線", "notes": ""},
    {"name": "巴海岸公園", "facilities": "2面2線", "notes": ""},
    {"name": "今台空港", "facilities": "1面2線", "notes": ""},
]

# 普通の駅間所要時分（秒）。上り・下りとも同じ（⇅で同一時分と指定されている）。
TOZAKA_MONORAIL_RUN_TIMES_SEC = [
    110,  # 山樺町-ジオスクエア
    100,  # ジオスクエア-皿具養鶏場前
    70,   # 皿具養鶏場前-朱雀島
    60,   # 朱雀島-流通センター
    80,   # 流通センター-みやこ橋
    70,   # みやこ橋-巴海岸公園
    120,  # 巴海岸公園-今台空港
]

# 空港快速の停車駅（山樺町・朱雀島・巴海岸公園・今台空港のみ。朱雀島は要望があれば停車、
# 通常は通過）。ジオスクエア・皿具養鶏場前・流通センター・みやこ橋は通過。
TOZAKA_MONORAIL_EXPRESS_STOPS = ["山樺町", "朱雀島", "巴海岸公園", "今台空港"]

# 空港快速の停車駅間の直行所要時分（秒）。停車駅の並び順に対応する。
TOZAKA_MONORAIL_EXPRESS_RUN_TIMES_SEC = [
    120,  # 山樺町-朱雀島
    135,  # 朱雀島-巴海岸公園
    210,  # 巴海岸公園-今台空港
]

TOZAKA_MONORAIL_NOTES = (
    "尾羽急本線・井問線とは接続しない独立した路線（モノレール）。"
    "普通は全駅に停車。空港快速はジオスクエア・皿具養鶏場前・流通センター・"
    "みやこ橋を通過し、朱雀島は要望があれば停車（通常は通過）。"
)

# ---------------------------------------------------------------------------
# 尾羽急高速線（千鳥 - 金田）
# ---------------------------------------------------------------------------
RAPID_LINE_SERVICE_TYPES = ["各停", "急行", "快速急行"]

RAPID_LINE_STATIONS = [
    {
        "name": "千鳥",
        "facilities": "尾羽急本線・千鳥支線・井問線と共通（各路線データを参照）",
        "stops": RAPID_LINE_SERVICE_TYPES,
        "notes": "尾羽急本線・千鳥支線・井問線と接続。",
    },
    {"name": "問屋町", "facilities": "2面4線", "stops": ["各停"], "notes": "井問線の問屋町と同一駅。"},
    {"name": "問屋蔵前", "facilities": "2面6線（中2線は通過線）", "stops": ["各停"], "notes": ""},
    {"name": "赤堀大沢", "facilities": "2面4線（中2線は通過線）", "stops": ["各停"], "notes": ""},
    {
        "name": "赤堀",
        "facilities": "2面4線",
        "stops": ["各停", "急行"],
        "notes": "赤堀アリーナ方面への支線があり、所要時分は70秒（詳細未設定）。",
    },
    {"name": "新赤堀", "facilities": "2面3線（中線あり）", "stops": ["各停"], "notes": ""},
    {"name": "塚野", "facilities": "2面2線", "stops": ["各停"], "notes": "塚野側から金田線へ入線可能。"},
    {
        "name": "金田",
        "facilities": "2面4線（真ん中は通過線）",
        "stops": RAPID_LINE_SERVICE_TYPES,
        "notes": "金田線と接続。",
    },
]

# 各停の駅間所要時分（秒）
RAPID_LINE_RUN_TIMES_SEC = [
    115,  # 千鳥-問屋町
    75,   # 問屋町-問屋蔵前
    75,   # 問屋蔵前-赤堀大沢
    90,   # 赤堀大沢-赤堀
    120,  # 赤堀-新赤堀
    60,   # 新赤堀-塚野
    100,  # 塚野-金田
]

# 急行・快速急行は上記以外の駅を通過するため、区間ごとの直行所要時分を別途定義
RAPID_LINE_EXPRESS_RUN_TIMES_SEC = {
    ("快速急行", "千鳥", "金田"): 415,
    ("急行", "千鳥", "赤堀"): 250,
    ("急行", "赤堀", "金田"): 190,
}

RAPID_LINE_NOTES = (
    "尾羽急高速線。千鳥方面で尾羽急本線・千鳥支線・井問線と、金田方面で金田線と接続。"
    "各停は全駅に停車、急行は千鳥・赤堀・金田のみ、快速急行は千鳥・金田のみ停車。"
    "塚野から金田線へ入線可能。"
)

# ---------------------------------------------------------------------------
# 金田線（金田 - 金田新都心）
# ---------------------------------------------------------------------------
KANADA_LINE_SERVICE_TYPES = ["各停", "急行", "快速急行"]

KANADA_LINE_STATIONS = [
    {
        "name": "金田",
        "facilities": "地下駅",
        "stops": KANADA_LINE_SERVICE_TYPES,
        "notes": "駅番号OK01。尾羽急高速線と接続（塚野側から入線）。",
    },
    {"name": "鵲橋", "facilities": "", "stops": ["各停"], "notes": "駅番号OK01-1。"},
    {"name": "金田市", "facilities": "", "stops": ["各停"], "notes": "駅番号OK02。"},
    {"name": "金田空港", "facilities": "", "stops": ["各停", "急行"], "notes": "駅番号OK03。"},
    {
        "name": "金田新都心",
        "facilities": "",
        "stops": KANADA_LINE_SERVICE_TYPES,
        "notes": "駅番号OK04。",
    },
]

KANADA_LINE_RUN_TIMES_SEC = [
    180,  # 金田-鵲橋
    120,  # 鵲橋-金田市
    90,   # 金田市-金田空港
    90,   # 金田空港-金田新都心
]

KANADA_LINE_NOTES = (
    "金田で尾羽急高速線と接続。各停は全駅に停車、"
    "急行は金田・金田空港・金田新都心のみ、快速急行は金田・金田新都心のみ停車。"
)

# ---------------------------------------------------------------------------
# 八原電鉄（小西谷 - 沼池）
# ---------------------------------------------------------------------------
KONISHITANI_LINE_SERVICE_TYPES = ["各停", "快速", "特急"]

KONISHITANI_LINE_STATIONS = [
    {"name": "小西谷", "facilities": "", "stops": KONISHITANI_LINE_SERVICE_TYPES, "notes": "起点。"},
    {"name": "土森", "facilities": "2面4線", "stops": KONISHITANI_LINE_SERVICE_TYPES, "notes": ""},
    {"name": "北川町", "facilities": "2面2線", "stops": ["各停"], "notes": ""},
    {
        "name": "坂上",
        "facilities": "2面3線（沼池方面に待避線あり）",
        "stops": ["各停", "快速"],
        "notes": "沼池方面（下り）の列車だけ待避できる。",
    },
    {"name": "長屋", "facilities": "2面2線", "stops": ["各停"], "notes": ""},
    {"name": "沼池", "facilities": "2面4線", "stops": KONISHITANI_LINE_SERVICE_TYPES, "notes": "終点。"},
]

# 各停の駅間所要時分（秒）
KONISHITANI_LINE_RUN_TIMES_SEC = [
    80,   # 小西谷-土森
    80,   # 土森-北川町
    80,   # 北川町-坂上
    60,   # 坂上-長屋
    90,   # 長屋-沼池
]

# 快速・特急は通過駅があるため、停車駅間の直行所要時分を別途定義（往復とも同じ）
KONISHITANI_LINE_EXPRESS_RUN_TIMES_SEC = {
    ("快速", "土森", "坂上"): 120,
    ("快速", "坂上", "沼池"): 130,
    ("特急", "土森", "沼池"): 240,
}

KONISHITANI_LINE_NOTES = (
    "各停は全駅に停車、快速は小西谷・土森・坂上・沼池のみ、特急は小西谷・土森・沼池のみ停車。"
    "待避ができるのは土森・沼池（2面4線）と、沼池方面のみ待避可能な坂上。"
)

# ---------------------------------------------------------------------------
# 番線情報（運転表の「番線」欄に使う）。ここに無い駅は番線欄を空欄にする。
#   no         : 番線の表示名（"1" など）
#   role       : main=通常の発着線 / refuge=待避線 / pass=通過線 / turnback=折り返し専用 / other=他線方面（自動では使わない）
#   heads      : この番線から（へ）出ていく向き。(路線キー, "Kudari"|"Nobori") の一覧。None なら向きを問わない。
#                Kudari/Nobori はその路線の駅一覧の並び順（本線なら尾羽原→千鳥が Kudari＝千鳥方面）。
#   also_main  : refuge の番線だが、この向きの列車には通常の発着線としても使う向き。
#   in_lines   : turnback の番線で、この路線から来た列車だけが使える、という指定。
# ---------------------------------------------------------------------------
_M, _I, _B, _R, _C = "obakyu_main", "itoi_line", "chidori_branch", "rapid_line", "kanada_line"
_K, _N = "Kudari", "Nobori"


def _t(no, role="main", heads=None, also_main=None, in_lines=None, note=""):
    return {
        "no": str(no), "role": role, "heads": heads, "also_main": also_main or [],
        "in_lines": in_lines, "note": note,
    }


TRACK_INFO = {
    "尾羽原": [_t(n) for n in range(1, 6)],
    "井口": [
        _t(1, "refuge", [(_M, _K), (_I, _K)], also_main=[(_I, _K)], note="千鳥方面待避線・飛岡線方面"),
        _t(2, "main", [(_M, _K)], note="千鳥方面"),
        _t(3, "main", [(_M, _N)], note="尾羽原方面"),
        _t(4, "refuge", [(_M, _N)], note="尾羽原方面待避線"),
    ],
    "梅郷": [
        _t(0, "other", [], note="飛岡方面"),
        _t(1, "main", [(_M, _K)], note="千鳥方面"),
        _t(2, "main", [(_M, _N)], note="尾羽原方面"),
    ],
    "安越": [
        _t(1, "refuge", [(_M, _K)], note="千鳥方面待避線"),
        _t(2, "main", [(_M, _K)], note="千鳥方面"),
        _t(3, "main", [(_M, _N)], note="尾羽原方面"),
        _t(4, "refuge", [(_M, _N)], note="尾羽原方面待避線"),
    ],
    "千峰": [
        _t(1, "main", [(_M, _K)], note="千鳥方面"),
        _t(2, "main", [(_M, _N)], note="尾羽原方面"),
        _t(3, "refuge", [(_M, _N)], note="尾羽原方面待避線"),
    ],
    "南雲谷": [
        _t(1, "main", [(_M, _K)], note="千鳥方面（両側に通過線あり）"),
        _t(2, "main", [(_M, _N)], note="尾羽原方面（両側に通過線あり）"),
        _t("通過線", "pass", [(_M, _K)], note="千鳥方面の通過線"),
        _t("通過線", "pass", [(_M, _N)], note="尾羽原方面の通過線"),
    ],
    "雲谷": [
        _t(1, "main", [(_M, _K)], note="千鳥方面"),
        _t(2, "main", [(_M, _N)], note="尾羽原方面"),
        _t(3, "refuge", [(_M, _N)], note="尾羽原方面待避線"),
    ],
    "高徳": [
        _t(1, "refuge", [(_M, _N)], note="尾羽原方面待避線"),
        _t(2, "main", [(_M, _N)], note="尾羽原方面"),
        _t(3, "main", [(_M, _K)], note="千鳥方面"),
        _t(4, "refuge", [(_M, _K)], note="千鳥方面待避線"),
    ],
    "紀田": [_t(n, "main", [(_M, _K)], note="千鳥方面") for n in (1, 2, 3)]
    + [_t(n, "main", [(_M, _N)], note="尾羽原方面") for n in (4, 5, 6)],
    "千鳥": [
        _t(0, "turnback", None, in_lines=[_I, _B], note="千鳥支線・問屋町から来た電車専用の折り返し線"),
        _t(1, "main", [(_M, _N)], note="尾羽原方面"),
        _t(2, "main", [(_R, _K)], note="高速線など方面"),
        _t(3, "refuge", [(_R, _K)], note="高速線など方面の待避線"),
    ],
    "金田": [  # 地上駅（尾羽急高速線側）
        _t(1, "refuge", [(_R, _N)], note="千鳥方面（高速線）待避線"),
        _t(2, "main", [(_R, _N)], note="高速線方面"),
        _t(3, "main", [(_C, _K)], note="金田線方面"),
        _t(4, "refuge", [(_C, _K)], note="金田線方面の待避線"),
    ],
    "本郷": [
        _t(1, "main", [(_I, _K), (_B, _K)], note="千鳥方面（千鳥支線・井問線方面）"),
        _t(2, "main", [(_I, _K)], note="千鳥方面"),
        _t(3, "main", [(_I, _N)], note="井口方面"),
        _t(4, "refuge", [(_I, _N), (_B, _N)], also_main=[(_B, _N)], note="千鳥支線からの電車と待避線"),
    ],
    "鵲橋": [
        _t(1, "main", [(_C, _N)], note="金田方面"),
        _t(2, "main", [(_C, _K)], note="金田市方面"),
        _t(3, "refuge", [(_C, _K)], note="金田市方面の待避線"),
    ],
    "金田新都心": [
        _t(1, "turnback", None, note="折り返し専用"),
        _t(2, "main", None, note="飛岡線方面と折り返し"),
        _t(3, "main", None, note="飛岡線方面と折り返し"),
    ],
    # この駅は現在の路線データにはない（参考情報として保存）
    "百鳥": [
        _t(1, "other", [], note="北尾羽方面"),
        _t(2, "other", [], note="金田方面"),
        _t(3, "other", [], note="金田方面"),
    ],
    "南箱倉": [
        _t(1, "turnback", None, note="折り返し線"),
        _t(2, "other", [], note="百鳥方面"),
        _t(3, "other", [], note="百鳥方面と逆方向"),
    ],
    "高徳空港": [
        _t("地下1", "other", [], note="地下"), _t("地下2", "other", [], note="地下"),
        _t("地上1", "other", [], note="地上"), _t("地上2", "other", [], note="地上"),
        _t("地上3", "other", [], note="地上"),
    ],
}

# 同じ駅名でも路線によって番線が違う駅（金田線の金田は地下駅）。(駅名, その駅が属する路線キー)
TRACK_INFO_BY_LINE = {
    ("金田", _C): [
        _t(11, "main", [(_C, _N), (_R, _N)], note="高速線方面"),
        _t(12, "main", [(_C, _K)], note="新都心方面"),
    ],
}


def _track_label(t: dict) -> str:
    name = f"{t['no']}番線" if str(t["no"]).isdigit() else str(t["no"])
    return f"{name}={t['note']}" if t["note"] else name


def build_track_context_text() -> str:
    """AIに渡す、駅ごとの番線情報の説明文。"""
    out = ["", "# 番線情報（運転表の番線欄に自動で使われる。ここに無い駅は空欄）"]
    for name, tracks in TRACK_INFO.items():
        out.append(f"- {name}: " + " / ".join(_track_label(t) for t in tracks))
    for (name, line), tracks in TRACK_INFO_BY_LINE.items():
        out.append(f"- {name}（{line}側）: " + " / ".join(_track_label(t) for t in tracks))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 餅壁BRT（BRT1〜BRT3、いずれも全停留所停車・双方向運行）
# ---------------------------------------------------------------------------
BRT_SERVICE_TYPES = ["BRT"]

MOCHIKABE_BRT1_STATIONS = [
    {"name": "本町営業所", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "本町", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "本社前", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "高阪", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "餅壁駅", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": "BRT2・BRT3と接続。"},
]
MOCHIKABE_BRT1_RUN_TIMES_SEC = [30, 50, 45, 45]  # 本町営業所-本町-本社前-高阪-餅壁駅
MOCHIKABE_BRT1_NOTES = "本町営業所 - 餅壁駅。全停留所に停車し、双方向とも同じ停留所に停車する。"

BRT2_SERVICE_TYPES = ["BRT", "BRT2急行"]

MOCHIKABE_BRT2_STATIONS = [
    {"name": "餅壁駅", "facilities": "バス停留所", "stops": BRT2_SERVICE_TYPES, "notes": "BRT1・BRT3と接続。"},
    {"name": "舞院", "facilities": "バス停留所", "stops": BRT2_SERVICE_TYPES, "notes": ""},
    {"name": "高尾", "facilities": "バス停留所", "stops": ["BRT"], "notes": "BRT2急行は通過。"},
    {
        "name": "くるみや",
        "facilities": "バス停留所",
        "stops": BRT2_SERVICE_TYPES,
        "notes": "正式表記は「木」+「区」を組み合わせた字に「宮」を続けたものだが、"
                 "該当する漢字が特定できないため読みのままひらがな表記にしている。",
    },
    {"name": "梅十字病院前", "facilities": "バス停留所", "stops": ["BRT"], "notes": "BRT2急行は通過。"},
    {"name": "串橋", "facilities": "バス停留所", "stops": BRT2_SERVICE_TYPES, "notes": ""},
]
MOCHIKABE_BRT2_RUN_TIMES_SEC = [80, 30, 50, 50, 70]  # 餅壁駅-舞院-高尾-くるみや-梅十字病院前-串橋
MOCHIKABE_BRT2_NOTES = (
    "餅壁駅 - 串橋。BRT（各停）は全停留所に停車し、双方向とも同じ停留所に停車する。"
    "BRT2急行は餅壁駅・舞院・くるみや・串橋のみに停車し、高尾・梅十字病院前は通過する。"
    "BRT2急行専用の走行レーン（急行線）があるため、各停との追い越しは問題にならない。"
)
# BRT2急行は高尾・梅十字病院前を通過するため、区間ごとの直行所要時分を別途定義
MOCHIKABE_BRT2_EXPRESS_RUN_TIMES_SEC = {
    ("BRT2急行", "餅壁駅", "舞院"): 60,
    ("BRT2急行", "舞院", "くるみや"): 60,
    ("BRT2急行", "くるみや", "串橋"): 85,
}


MOCHIKABE_BRT3_STATIONS = [
    {"name": "餅壁駅", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": "BRT1・BRT2と接続。循環系統の起終点。"},
    {"name": "アクロス", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "夏吉", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "東新地", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "望洲町", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "若潟駅", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": ""},
    {"name": "餅壁駅", "facilities": "バス停留所", "stops": BRT_SERVICE_TYPES, "notes": "循環系統の起終点（1周して戻る）。"},
]
MOCHIKABE_BRT3_RUN_TIMES_SEC = [30, 30, 30, 30, 45, 45]  # 餅壁駅-アクロス-夏吉-東新地-望洲町-若潟駅-餅壁駅
MOCHIKABE_BRT3_NOTES = (
    "餅壁駅発着の循環（ループ）系統。餅壁駅→アクロス→夏吉→東新地→望洲町→若潟駅→餅壁駅の順に"
    "一周する。逆回りの系統としても運行できる。"
)


# ---------------------------------------------------------------------------
# 虹の原BRT（BRT1・BRT1-2・BRT1-4。いずれも一方通行の循環系統で、折り返しなし）
# ---------------------------------------------------------------------------

# --- BRT1: あおなみセンター発着の一方通行循環 ---
# あおなみセンター-虹の原中央間は普段の往復と同じように運行されるが、
# 虹の原中央-鶴巻団地-月見原-運動公園-春町公園-あけぼの-虹の原中央のループ部分は
# 一方通行（逆回りはしない）。1周ぶんの経路として1本の片道列車で表現する。
NIJINOHARA_BRT1_STATIONS = [
    {"name": "あおなみセンター", "facilities": "バス停留所", "stops": ["BRT1"], "notes": "車庫（鶴巻団地）からの出庫先。"},
    {"name": "虹の原中央", "facilities": "バス停留所", "stops": ["BRT1"], "notes": "ループの起点（出）。"},
    {"name": "鶴巻団地", "facilities": "バス停留所", "stops": ["BRT1"], "notes": "車庫あり。"},
    {"name": "波平入口", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
    {"name": "月見原", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
    {"name": "運動公園", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
    {"name": "春町公園", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
    {"name": "あけぼの", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
    {"name": "虹の原中央", "facilities": "バス停留所", "stops": ["BRT1"], "notes": "ループの終点（戻り）。"},
    {"name": "あおなみセンター", "facilities": "バス停留所", "stops": ["BRT1"], "notes": ""},
]
NIJINOHARA_BRT1_RUN_TIMES_SEC = [45, 60, 40, 35, 45, 45, 45, 60, 45]
NIJINOHARA_BRT1_NOTES = (
    "あおなみセンター発着の一方通行循環系統（逆回りはしない）。"
    "あおなみセンター〜虹の原中央間は通常どおり運行し、虹の原中央から先は"
    "鶴巻団地→波平入口→月見原→運動公園→春町公園→あけぼの→虹の原中央の順に1周してから"
    "あおなみセンターへ戻る。車庫は鶴巻団地にあり、出庫時は"
    "鶴巻団地→虹の原中央→あおなみセンターの順で運行する。"
)

# --- BRT1-2: あけぼの止まり（あけぼので運行終了、折り返しなし） ---
NIJINOHARA_BRT1_2_STATIONS = [
    {"name": "あおなみセンター", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "虹の原中央", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "鶴巻団地", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "波平入口", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "月見原", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "運動公園", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "春町公園", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": ""},
    {"name": "あけぼの", "facilities": "バス停留所", "stops": ["BRT1-2"], "notes": "終点。ここから先へは折り返さない。"},
]
NIJINOHARA_BRT1_2_RUN_TIMES_SEC = [45, 60, 40, 35, 45, 45, 45]
NIJINOHARA_BRT1_2_NOTES = "あおなみセンターからあけぼの止まりの系統。あけぼのから先の折り返しはできない。"

# --- BRT1-4: 虹の原中央〜美南鳥羽（往路と復路で経由地が異なる一方通行の周回） ---
NIJINOHARA_BRT1_4_STATIONS = [
    {"name": "虹の原中央", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "団地西", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "月見原", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "九十九町", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "美南鳥羽", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": "折り返し地点。"},
    {"name": "九十九町", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "運動公園", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "春町公園", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "虹の原中央", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
    {"name": "あおなみセンター", "facilities": "バス停留所", "stops": ["BRT1-4"], "notes": ""},
]
NIJINOHARA_BRT1_4_RUN_TIMES_SEC = [40, 40, 30, 40, 40, 45, 45, 90, 45]
NIJINOHARA_BRT1_4_NOTES = (
    "虹の原中央から団地西・月見原・九十九町を経て美南鳥羽へ向かい、"
    "美南鳥羽からは運動公園・春町公園を経由する別経路で虹の原中央・あおなみセンターへ戻る、"
    "往路と復路で経由地が異なる一方通行の系統。"
)


# ---------------------------------------------------------------------------
# 直通運転（複数路線をまたぐダイヤ）用データ
# ---------------------------------------------------------------------------
# 路線ごとに種別名が違う（本線の「各停」＝井問線の「普通」など）ため、直通ダイヤでは
# 下の「統一種別名」で種別を指定する。値は {路線キー: その路線での種別名}。
THROUGH_SERVICE_ORDER = ["各停", "準急", "快速", "急行", "快速急行"]  # 下位→上位の順
THROUGH_SERVICE_ALIASES = {
    "各停": {"obakyu_main": "各停", "rapid_line": "各停", "kanada_line": "各停",
             "itoi_line": "普通", "chidori_branch": "普通"},
    "準急": {"obakyu_main": "準急", "itoi_line": "快速"},
    "快速": {"obakyu_main": "快速", "itoi_line": "快速"},
    "急行": {"obakyu_main": "急行", "rapid_line": "急行", "kanada_line": "急行", "itoi_line": "急行"},
    "快速急行": {"obakyu_main": "快速急行", "rapid_line": "快速急行", "kanada_line": "快速急行",
                 "itoi_line": "急行"},
}
# 直通ダイヤに使える路線（上の対応表に載っている路線）と、路線どうしの接続駅
THROUGH_JUNCTIONS_TEXT = (
    "井口（尾羽急本線×井問線）、千鳥（尾羽急本線×尾羽急高速線×井問線×千鳥支線）、"
    "問屋町（尾羽急高速線×井問線）、本郷（井問線×千鳥支線）、金田（尾羽急高速線×金田線）"
)


# ---------------------------------------------------------------------------
# 種別ごとの表示色（ダイヤグラム・.oud2・運転表で共通）。種別名で決まるので、
# 路線が違っても同じ種別（例: 急行）は同じ色になる。
# ---------------------------------------------------------------------------
SERVICE_COLORS_RGB = {
    "各停": "#333333",
    "普通": "#333333",
    "BRT": "#333333",
    "準急": "#1f9d3a",
    "快速": "#e67e00",
    "空港快速": "#00a3a3",
    "急行": "#d62728",
    "BRT2急行": "#d62728",
    "快速急行": "#1f4fd8",
    "特急": "#7b2cbf",
    "区間急行": "#8e44ad",
    "エアポート急行": "#d81b8a",
}
_FALLBACK_SERVICE_COLORS = ["#7f4f24", "#0b7285", "#a61e4d", "#5f3dc4", "#868e96"]


def service_color(name: str, fallback_index: int = 0) -> str:
    """種別名に対応する色（#RRGGBB）を返す。対応表にない種別は予備の色を順に使う。"""
    if name in SERVICE_COLORS_RGB:
        return SERVICE_COLORS_RGB[name]
    return _FALLBACK_SERVICE_COLORS[fallback_index % len(_FALLBACK_SERVICE_COLORS)]


def build_line_context_text() -> str:
    """AI（Gemini）にダイヤ作成の前提条件として渡すテキストを組み立てる。"""
    lines = ["# 尾羽急本線 路線データ", ""]
    lines.append(f"運行種別: {', '.join(SERVICE_TYPES)}")
    lines.append("")
    lines.append("## 駅一覧（起点から終点の順）")
    for i, st in enumerate(STATIONS):
        lines.append(
            f"- {st['code']} {st['name']}: 設備={st['facilities']} / "
            f"停車種別={'・'.join(st['stops'])}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )

    lines.append("")
    lines.append("## 駅間所要時分（秒）")
    for i in range(len(STATIONS) - 1):
        a = STATIONS[i]["name"]
        b = STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {RUN_TIMES_SEC[i]}秒")

    # --- 千鳥支線 ---
    lines.append("")
    lines.append("# 千鳥支線 路線データ（本郷 - 千鳥）")
    lines.append(CHIDORI_BRANCH_NOTES)
    lines.append("")
    lines.append("## 駅一覧（本郷から千鳥の順）")
    for st in CHIDORI_BRANCH_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities']}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 駅間所要時分（秒）")
    for i in range(len(CHIDORI_BRANCH_STATIONS) - 1):
        a = CHIDORI_BRANCH_STATIONS[i]["name"]
        b = CHIDORI_BRANCH_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {CHIDORI_BRANCH_RUN_TIMES_SEC[i]}秒")

    # --- 井問線 ---
    lines.append("")
    lines.append("# 井問線（いといせん）路線データ（井口 - 千鳥）")
    lines.append(f"運行種別: {', '.join(ITOI_LINE_SERVICE_TYPES)}")
    lines.append(ITOI_LINE_NOTES)
    lines.append("")
    lines.append("## 駅一覧（井口から千鳥の順）")
    for st in ITOI_LINE_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities']} / "
            f"停車種別={'・'.join(st['stops'])}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 駅間所要時分（秒）")
    for i in range(len(ITOI_LINE_STATIONS) - 1):
        a = ITOI_LINE_STATIONS[i]["name"]
        b = ITOI_LINE_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {ITOI_LINE_RUN_TIMES_SEC[i]}秒")
    lines.append("")
    lines.append("## 急行の区間直行所要時分（秒）")
    for (a, b), sec in ITOI_LINE_EXPRESS_RUN_TIMES_SEC.items():
        lines.append(f"- {a} - {b}: {sec}秒")

    # --- 東阪モノレール ---
    lines.append("")
    lines.append("# 東阪モノレール 路線データ（山樺町 - 今台空港）")
    lines.append(f"運行種別: {', '.join(TOZAKA_MONORAIL_SERVICE_TYPES)}")
    lines.append(TOZAKA_MONORAIL_NOTES)
    lines.append("")
    lines.append("## 駅一覧（山樺町から今台空港の順、普通は全駅停車）")
    for st in TOZAKA_MONORAIL_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities']}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 普通の駅間所要時分（秒）")
    for i in range(len(TOZAKA_MONORAIL_STATIONS) - 1):
        a = TOZAKA_MONORAIL_STATIONS[i]["name"]
        b = TOZAKA_MONORAIL_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {TOZAKA_MONORAIL_RUN_TIMES_SEC[i]}秒")
    lines.append("")
    lines.append(f"## 空港快速の停車駅: {'・'.join(TOZAKA_MONORAIL_EXPRESS_STOPS)}")
    lines.append("## 空港快速の停車駅間の直行所要時分（秒）")
    for i in range(len(TOZAKA_MONORAIL_EXPRESS_STOPS) - 1):
        a = TOZAKA_MONORAIL_EXPRESS_STOPS[i]
        b = TOZAKA_MONORAIL_EXPRESS_STOPS[i + 1]
        lines.append(f"- {a} - {b}: {TOZAKA_MONORAIL_EXPRESS_RUN_TIMES_SEC[i]}秒")

    # --- 尾羽急高速線 ---
    lines.append("")
    lines.append("# 尾羽急高速線 路線データ（千鳥 - 金田）")
    lines.append(f"運行種別: {', '.join(RAPID_LINE_SERVICE_TYPES)}")
    lines.append(RAPID_LINE_NOTES)
    lines.append("")
    lines.append("## 駅一覧（千鳥から金田の順）")
    for st in RAPID_LINE_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities']} / "
            f"停車種別={'・'.join(st['stops'])}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 各停の駅間所要時分（秒）")
    for i in range(len(RAPID_LINE_STATIONS) - 1):
        a = RAPID_LINE_STATIONS[i]["name"]
        b = RAPID_LINE_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {RAPID_LINE_RUN_TIMES_SEC[i]}秒")
    lines.append("")
    lines.append("## 急行・快速急行の区間直行所要時分（秒）")
    for (service, a, b), sec in RAPID_LINE_EXPRESS_RUN_TIMES_SEC.items():
        lines.append(f"- [{service}] {a} - {b}: {sec}秒")

    # --- 金田線 ---
    lines.append("")
    lines.append("# 金田線 路線データ（金田 - 金田新都心）")
    lines.append(f"運行種別: {', '.join(KANADA_LINE_SERVICE_TYPES)}")
    lines.append(KANADA_LINE_NOTES)
    lines.append("")
    lines.append("## 駅一覧（金田から金田新都心の順）")
    for st in KANADA_LINE_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities'] or '未設定'} / "
            f"停車種別={'・'.join(st['stops'])}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 各停の駅間所要時分（秒）")
    for i in range(len(KANADA_LINE_STATIONS) - 1):
        a = KANADA_LINE_STATIONS[i]["name"]
        b = KANADA_LINE_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {KANADA_LINE_RUN_TIMES_SEC[i]}秒")

    # --- 八原電鉄 ---
    lines.append("")
    lines.append("# 八原電鉄 路線データ（小西谷 - 沼池）")
    lines.append(f"運行種別: {', '.join(KONISHITANI_LINE_SERVICE_TYPES)}")
    lines.append(KONISHITANI_LINE_NOTES)
    lines.append("")
    lines.append("## 駅一覧（小西谷から沼池の順）")
    for st in KONISHITANI_LINE_STATIONS:
        lines.append(
            f"- {st['name']}: 設備={st['facilities'] or '未設定'} / "
            f"停車種別={'・'.join(st['stops'])}"
            + (f" / 備考={st['notes']}" if st["notes"] else "")
        )
    lines.append("")
    lines.append("## 各停の駅間所要時分（秒）")
    for i in range(len(KONISHITANI_LINE_STATIONS) - 1):
        a = KONISHITANI_LINE_STATIONS[i]["name"]
        b = KONISHITANI_LINE_STATIONS[i + 1]["name"]
        lines.append(f"- {a} - {b}: {KONISHITANI_LINE_RUN_TIMES_SEC[i]}秒")
    lines.append("")
    lines.append("## 快速・特急の停車駅間の直行所要時分（秒）")
    for (service, a, b), sec in KONISHITANI_LINE_EXPRESS_RUN_TIMES_SEC.items():
        lines.append(f"- [{service}] {a} - {b}: {sec}秒")

    # --- 餅壁BRT ---
    brt_routes = [
        ("BRT1", MOCHIKABE_BRT1_STATIONS, MOCHIKABE_BRT1_RUN_TIMES_SEC, MOCHIKABE_BRT1_NOTES),
        ("BRT2", MOCHIKABE_BRT2_STATIONS, MOCHIKABE_BRT2_RUN_TIMES_SEC, MOCHIKABE_BRT2_NOTES),
        ("BRT3", MOCHIKABE_BRT3_STATIONS, MOCHIKABE_BRT3_RUN_TIMES_SEC, MOCHIKABE_BRT3_NOTES),
    ]
    lines.append("")
    lines.append("# 餅壁BRT 路線データ（BRT1・BRT2・BRT3の3系統）")
    lines.append(
        "各系統とも基本の運行種別はBRT（各停）で、全停留所に停車し、双方向（往復）とも運行する。"
        "BRT2のみBRT2急行も運行しており、一部停留所を通過する。"
    )
    for route_name, route_stations, route_times, route_notes in brt_routes:
        lines.append("")
        lines.append(f"## {route_name}（{route_stations[0]['name']} - {route_stations[-1]['name']}）")
        lines.append(route_notes)
        for st in route_stations:
            lines.append(
                f"- {st['name']}: 停車種別={'・'.join(st['stops'])}"
                + (f" / 備考={st['notes']}" if st["notes"] else "")
            )
        lines.append(f"### {route_name}の停留所間所要時分（秒、BRT＝各停）")
        for i in range(len(route_stations) - 1):
            a = route_stations[i]["name"]
            b = route_stations[i + 1]["name"]
            lines.append(f"- {a} - {b}: {route_times[i]}秒")

    lines.append("")
    lines.append("### BRT2急行の停車駅間の直行所要時分（秒）")
    for (service, a, b), sec in MOCHIKABE_BRT2_EXPRESS_RUN_TIMES_SEC.items():
        lines.append(f"- {a} - {b}: {sec}秒")

    # --- 虹の原BRT ---
    aonami_routes = [
        ("BRT1", NIJINOHARA_BRT1_STATIONS, NIJINOHARA_BRT1_RUN_TIMES_SEC, NIJINOHARA_BRT1_NOTES),
        ("BRT1-2", NIJINOHARA_BRT1_2_STATIONS, NIJINOHARA_BRT1_2_RUN_TIMES_SEC, NIJINOHARA_BRT1_2_NOTES),
        ("BRT1-4", NIJINOHARA_BRT1_4_STATIONS, NIJINOHARA_BRT1_4_RUN_TIMES_SEC, NIJINOHARA_BRT1_4_NOTES),
    ]
    lines.append("")
    lines.append("# 虹の原BRT 路線データ（BRT1・BRT1-2・BRT1-4の3系統）")
    lines.append(
        "いずれも一方通行の循環・片道系統で、折り返し運転は行わない"
        "（逆回りのダイヤは存在しない）。"
    )
    for route_name, route_stations, route_times, route_notes in aonami_routes:
        lines.append("")
        lines.append(f"## {route_name}（{route_stations[0]['name']}発 → {route_stations[-1]['name']}着）")
        lines.append(route_notes)
        for st in route_stations:
            lines.append(
                f"- {st['name']}"
                + (f"（備考: {st['notes']}）" if st["notes"] else "")
            )
        lines.append(f"### {route_name}の停留所間所要時分（秒）")
        for i in range(len(route_stations) - 1):
            a = route_stations[i]["name"]
            b = route_stations[i + 1]["name"]
            lines.append(f"- {a} - {b}: {route_times[i]}秒")

    # --- 直通運転 ---
    lines.append("")
    lines.append("# 直通運転（複数路線をまたぐダイヤ）の扱い")
    lines.append(
        "尾羽急本線・尾羽急高速線・井問線・千鳥支線・金田線は、接続駅でつなげて1本の路線として"
        "ダイヤを作れる（環状のようにつなげてもよい）。つなげられる接続駅: "
        + THROUGH_JUNCTIONS_TEXT + "。"
    )
    lines.append("直通ダイヤでは種別を次の統一種別名で指定する（括弧内がその路線での実際の種別名）。")
    for unified in THROUGH_SERVICE_ORDER:
        mapping = THROUGH_SERVICE_ALIASES[unified]
        lines.append(f"- {unified}: " + "、".join(f"{k}（{v}）" for k, v in mapping.items()))
    lines.append(
        "ある路線に該当する種別がない場合は、その路線ではより下位の種別（なければ各停）の停車駅で運転する。"
    )
    lines.append(
        "【接続の制約】井問線と尾羽急本線は、井口から安越方面（尾羽原と反対側）にしかつながっていない。"
        "井問線から尾羽原へは直通できない。環状にする場合は「井口→安越方面→…→千鳥→(尾羽急高速線)問屋町"
        "→(井問線)本郷→…→井口」の向きで、井口に戻ったらまた安越方面へ進む。"
        "尾羽原は列車の始発駅としてだけ使い、井問線から来た列車は井口で終着して井口始発になる。"
    )

    lines.append(build_track_context_text())
    return "\n".join(lines)
