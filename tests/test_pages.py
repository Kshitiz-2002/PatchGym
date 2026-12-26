from helpers import make_task

from patchgym.pages import diff_block, page, review_page


def test_task_text_is_escaped() -> None:
    task = make_task().model_copy(update={"issue": "<script>alert(1)</script>"})
    html = review_page({task.id: task})
    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)" in html


def test_pages_forbid_scripts() -> None:
    assert "default-src 'none'" in page("t", "")


def test_diff_lines_are_marked_and_escaped() -> None:
    html = diff_block("--- a/x\n+++ b/x\n-<b>\n+ok\n")
    assert '<span class="del">-&lt;b&gt;</span>' in html
    assert '<span class="add">+ok</span>' in html
    assert "--- a/x\n" in html
