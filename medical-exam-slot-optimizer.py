import pandas as pd
from dataclasses import dataclass
from typing import List, Optional


# =========================
# モデル定義
# =========================

@dataclass
class PatientRequest:
    patient_id: str
    name: str
    exam_minutes: int
    priority: int  # 1: 高, 2: 中, 3: 低
    preferred_slot: str  # "morning" / "afternoon" / "any"


@dataclass
class ExamSlot:
    start_min: int  # 例: 9:00 → 540
    end_min: int
    patient_id: Optional[str] = None
    name: Optional[str] = None
    priority: Optional[int] = None


# =========================
# ユーティリティ
# =========================

def minutes_to_hhmm(m: int) -> str:
    h = m // 60
    mm = m % 60
    return f"{h:02d}:{mm:02d}"


def create_day_slots(
    start_hour: int = 9,
    end_hour: int = 17,
    unit_minutes: int = 10
) -> List[ExamSlot]:
    """
    1日分のスロットを10分刻みで生成
    """
    slots: List[ExamSlot] = []
    start_min = start_hour * 60
    end_min = end_hour * 60

    cur = start_min
    while cur < end_min:
        slots.append(ExamSlot(start_min=cur, end_min=cur + unit_minutes))
        cur += unit_minutes
    return slots


def slot_range_for_preference(slots: List[ExamSlot], preferred_slot: str) -> List[int]:
    """
    希望時間帯に応じて、使用可能なスロットのインデックスを返す
    """
    if preferred_slot == "morning":
        # 9:00〜12:00
        return [i for i, s in enumerate(slots) if s.start_min < 12 * 60]
    elif preferred_slot == "afternoon":
        # 13:00〜17:00
        return [i for i, s in enumerate(slots) if s.start_min >= 13 * 60]
    else:
        # any
        return list(range(len(slots)))


# =========================
# スケジューリングロジック（貪欲法）
# =========================

def assign_patients_to_slots(
    patients: List[PatientRequest],
    slots: List[ExamSlot],
    unit_minutes: int = 10
) -> None:
    """
    優先度の高い患者から順に、希望時間帯の中で
    連続した空きスロットを貪欲に確保していく。
    """

    # 優先度 → 検査時間の長い順でソート
    patients_sorted = sorted(
        patients,
        key=lambda p: (p.priority, -p.exam_minutes)
    )

    for p in patients_sorted:
        needed_units = p.exam_minutes // unit_minutes
        candidate_indices = slot_range_for_preference(slots, p.preferred_slot)

        assigned = False

        # 希望範囲内で連続した空きスロットを探す
        for i in candidate_indices:
            # 連続で必要数確保できるか
            if i + needed_units > len(slots):
                continue

            segment = slots[i:i + needed_units]
            if any(s.patient_id is not None for s in segment):
                continue  # どこか埋まっている

            # ここで確保
            for s in segment:
                s.patient_id = p.patient_id
                s.name = p.name
                s.priority = p.priority

            assigned = True
            break

        if not assigned:
            print(f"[WARN] {p.name} さんの検査枠を確保できませんでした。")


# =========================
# サンプルデータ
# =========================

def sample_patients() -> List[PatientRequest]:
    return [
        PatientRequest("P001", "佐藤", 40, 1, "morning"),
        PatientRequest("P002", "鈴木", 30, 2, "any"),
        PatientRequest("P003", "高橋", 20, 1, "afternoon"),
        PatientRequest("P004", "田中", 60, 3, "any"),
        PatientRequest("P005", "伊藤", 30, 2, "morning"),
    ]


# =========================
# 出力（タイムテーブル表示）
# =========================

def build_timetable_df(slots: List[ExamSlot]) -> pd.DataFrame:
    records = []
    for s in slots:
        records.append(
            {
                "start": minutes_to_hhmm(s.start_min),
                "end": minutes_to_hhmm(s.end_min),
                "patient_id": s.patient_id or "",
                "name": s.name or "",
                "priority": s.priority if s.priority is not None else "",
            }
        )
    df = pd.DataFrame(records)
    return df


def main():
    # 1日のスロット生成（9:00〜17:00、10分刻み）
    slots = create_day_slots(start_hour=9, end_hour=17, unit_minutes=10)

    # サンプル患者
    patients = sample_patients()

    # 割り当て実行
    assign_patients_to_slots(patients, slots, unit_minutes=10)

    # タイムテーブル表示
    df = build_timetable_df(slots)
    print("=== 検査タイムテーブル ===")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
