"""Test của riêng tôi cho B1 (canary sticky) và B2 (PSI).

Session id được chọn theo bucket thật của router, nên test sẽ FAIL nếu `assign` bốc thăm lại ở mỗi lượt
(thay vì gán cohort một lần cho mỗi session).
"""

import pytest

from lab.canary import StickyRouter
from lab.drift import CATEGORIES, drift_level, psi


def find_session(router: StickyRouter, low: int, high: int) -> str:
    """Session đầu tiên có low <= bucket < high."""
    for i in range(10_000):
        sid = f"ticket-{i}"
        if low <= router.bucket(sid) < high:
            return sid
    raise AssertionError("không tìm được session phù hợp")


# ---------- B1: canary sticky ----------
def test_session_keeps_bundle_when_percent_increases():
    r = StickyRouter()
    sid = find_session(r, 5, 50)          # bucket >= 5: stable ở 5%, nhưng sẽ là canary nếu bốc thăm lại ở 50%
    r.set_percent(5)
    assert r.assign(sid) == "stable"
    r.set_percent(50)
    assert r.assign(sid) == "stable"      # ticket đang mở KHÔNG được đổi bundle giữa chừng
    assert r.assign(find_session(r, 0, 5)) == "canary"  # session mới thì áp tỉ lệ mới


def test_canary_session_stays_canary_when_percent_drops_to_zero():
    r = StickyRouter()
    sid = find_session(r, 0, 5)
    r.set_percent(5)
    assert r.assign(sid) == "canary"
    r.set_percent(0)
    assert r.assign(sid) == "canary"      # đã gán thì giữ nguyên, kể cả khi tỉ lệ về 0


def test_abort_drains_canary_and_routes_new_sessions_to_stable():
    r = StickyRouter()
    r.set_percent(100)
    open_ids = ["t-b", "t-a", "t-c"]
    for sid in open_ids:
        assert r.assign(sid) == "canary"
    assert r.abort() == ["t-a", "t-b", "t-c"]       # sắp xếp tăng dần
    assert r.canary_percent == 0 and r.aborted
    assert r.assign("t-a") == "canary"               # session đang mở vẫn ở canary để drain có kiểm soát
    assert r.assign("t-new") == "stable"             # session mới về stable
    r.set_percent(100)
    assert r.assign("t-new-2") == "stable"           # đã abort thì không bật lại canary


def test_end_session_releases_assignment():
    r = StickyRouter()
    sid = find_session(r, 0, 10)
    r.set_percent(10)
    assert r.assign(sid) == "canary"
    r.end_session(sid)
    r.set_percent(0)
    assert r.assign(sid) == "stable"                 # ticket mới cùng id được gán lại theo tỉ lệ hiện tại


def test_percent_out_of_range_raises():
    with pytest.raises(ValueError):
        StickyRouter().set_percent(101)


# ---------- B2: PSI ----------
def test_psi_identical_distributions_is_zero():
    e = {k: 0.2 for k in CATEGORIES}
    assert psi(e, e) == 0


def test_psi_is_non_negative_and_flags_big_shift():
    e = {"giao_tre": 0.3, "hang_hong": 0.1, "sai_dia_chi": 0.3, "hoan_tien": 0.2, "khac": 0.1}
    a = {"giao_tre": 0.7, "hang_hong": 0.05, "sai_dia_chi": 0.1, "hoan_tien": 0.1, "khac": 0.05}
    v = psi(e, a)
    assert v > 0.2 and drift_level(v) == "drift"


def test_psi_handles_missing_category_with_eps():
    v = psi({"a": 1.0}, {"a": 0.5, "b": 0.5})
    assert v > 0 and v == v                          # không chia cho 0, không NaN
