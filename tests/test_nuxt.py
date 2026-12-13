"""Tests for Nuxt 3 __NUXT_DATA__ decoder."""

from jobsurf.nuxt import extract_nuxt_data


def test_extract_nuxt_data_dereferences_wrappers() -> None:
    html = """
    <html><body>
    <script id="__NUXT_DATA__" type="application/json">
    [
      ["ShallowReactive", 1],
      {"data": 2, "empty": 5},
      ["Reactive", 3],
      {"careers": 4},
      [6],
      ["EmptyRef"],
      {"job_id": 7, "title": 8},
      42,
      "Java Intern"
    ]
    </script>
    </body></html>
    """
    decoded = extract_nuxt_data(html)
    assert decoded["empty"] is None
    assert decoded["data"]["careers"] == [{"job_id": 42, "title": "Java Intern"}]
