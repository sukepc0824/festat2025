import re
import pandas as pd
from datasets import load_dataset
from music21 import key, roman, pitch

# テンションコードの検出用パターン（7, 9, 11, 13など）
tension_pattern = re.compile(r"(?:7|9|11|13)")

# ダイアトニックコード（Cメジャー）との比較による代理コードの簡易判定
diatonic_set = {"C", "Dm", "Em", "F", "G", "Am", "Bdim"}


# コードのルートを抽出（例："Am7" → "A", "Cmaj7/G" → "C"）
def extract_root(chord):
    chord = chord.split("/")[0]  # スラッシュコードのベース除去
    match = re.match(r"[A-G][#b]?", chord)
    return match.group() if match else None

def complexity_metrics(chord_list):
    total = len(chord_list)
    if total == 0:
        return {
            "unique_codes": 0,
            "tension_ratio": 0,
            "change_rate": 0,
            "borrowed_ratio": 0,
            "modulations": 0
        }

    roots = [extract_root(c) for c in chord_list if extract_root(c)]
    changes = sum(1 for a, b in zip(chord_list, chord_list[1:]) if a != b)

    # ✅ ここが修正済みの転調検出部分
    mod_count = sum(
        1 for a, b in zip(roots, roots[1:])
        if a and b and abs(pitch.Pitch(a).midi - pitch.Pitch(b).midi) >= 5
    )

    unique = len(set(chord_list))
    tension = sum(bool(tension_pattern.search(c)) for c in chord_list)
    borrowed = sum(1 for c in chord_list if c not in diatonic_set)

    return {
        "unique_codes": unique,
        "tension_ratio": tension / total,
        "change_rate": changes / total,
        "borrowed_ratio": borrowed / total,
        "modulations": mod_count
    }


# セクションタグ（<verse_1>など）を除去してコードリスト化
def parse_chords(chord_str):
    tokens = re.sub(r"<[^>]+>", "", chord_str).split()
    return tokens


# データセット読み込み
ds = load_dataset("ailsntua/Chordonomicon", split="train")
df = ds.to_pandas()

# 日付から年・年代を抽出
df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
df["year"] = df["release_date"].dt.year
df["decade"] = (df["year"] // 10 * 10).astype("Int64")

# コード進行をパース
df["chord_list"] = df["chords"].apply(parse_chords)

# 指標を計算
metrics_df = df["chord_list"].apply(lambda lst: pd.Series(complexity_metrics(lst)))

# 結合して新しいDataFrameへ
df = pd.concat([df, metrics_df], axis=1)

# 出力サンプル表示（先頭5件）
print(
    df[
        [
            "title",
            "year",
            "decade",
            "unique_codes",
            "tension_ratio",
            "change_rate",
            "borrowed_ratio",
            "modulations",
        ]
    ].head()
)
