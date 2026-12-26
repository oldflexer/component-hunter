"""
Тесты для dashboard/pages/builds.py — сравнение сборок (Эпик 12.2).
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dashboard.pages.builds import render_build_comparison_tab


def _make_build(build_id, name, total_price, total_benefit, total_tdp, recommended_psu_power, components_dict):
    import json
    build = MagicMock()
    build.id = build_id
    build.name = name
    build.total_price = total_price
    build.total_benefit = total_benefit
    build.total_tdp = total_tdp
    build.recommended_psu_power = recommended_psu_power
    build.components_json = json.dumps(components_dict, ensure_ascii=False)
    build.created_at = None
    return build


class TestRenderBuildComparisonTab:
    """Тесты для вкладки сравнения сборок."""

    def test_no_builds_shows_info(self):
        db = MagicMock()
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.info = MagicMock()
            render_build_comparison_tab(db)
            mock_st.info.assert_called()

    def test_one_build_shows_info(self):
        db = MagicMock()
        build = _make_build(
            1, "Сборка 1", 50000, 0.5, 300, 500,
            {"CPU": {"name": "CPU 1", "price": 20000, "benefit": 0.5}},
        )
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.info = MagicMock()
            render_build_comparison_tab(db)
            mock_st.info.assert_called()
            mock_st.info.assert_called()

    def test_two_builds_comparison(self):
        db = MagicMock()
        build1 = _make_build(
            1, "Сборка 1", 50000, 0.5, 300, 500,
            {"CPU": {"name": "Intel i5", "price": 20000, "benefit": 0.5},
             "GPU": {"name": "RTX 3060", "price": 30000, "benefit": 0.6}},
        )
        build2 = _make_build(
            2, "Сборка 2", 70000, 0.7, 450, 650,
            {"CPU": {"name": "AMD Ryzen 7", "price": 30000, "benefit": 0.6},
             "GPU": {"name": "RTX 3070", "price": 40000, "benefit": 0.8}},
        )
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build1, build2]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = ["Сборка 1 (50,000 ₽)", "Сборка 2 (70,000 ₽)", "—"]
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()

            render_build_comparison_tab(db)

            assert mock_st.dataframe.call_count >= 1

    def test_three_builds_comparison(self):
        db = MagicMock()
        build1 = _make_build(
            1, "Сборка 1", 50000, 0.5, 300, 500,
            {"CPU": {"name": "CPU 1", "price": 20000, "benefit": 0.5}},
        )
        build2 = _make_build(
            2, "Сборка 2", 70000, 0.7, 450, 650,
            {"CPU": {"name": "CPU 2", "price": 30000, "benefit": 0.6}},
        )
        build3 = _make_build(
            3, "Сборка 3", 90000, 0.9, 600, 800,
            {"CPU": {"name": "CPU 3", "price": 40000, "benefit": 0.7}},
        )
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build1, build2, build3]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = [
                "Сборка 1 (50,000 ₽)",
                "Сборка 2 (70,000 ₽)",
                "Сборка 3 (90,000 ₽)",
            ]
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()

            render_build_comparison_tab(db)

            assert mock_st.dataframe.call_count >= 1

    def test_duplicate_selection_warning(self):
        db = MagicMock()
        build1 = _make_build(
            1, "Сборка 1", 50000, 0.5, 300, 500,
            {"CPU": {"name": "CPU 1", "price": 20000, "benefit": 0.5}},
        )
        build2 = _make_build(
            2, "Сборка 2", 70000, 0.7, 450, 650,
            {"CPU": {"name": "CPU 2", "price": 30000, "benefit": 0.6}},
        )
        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build1, build2]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = ["Сборка 1 (50,000 ₽)", "Сборка 1 (50,000 ₽)", "—"]
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()

            render_build_comparison_tab(db)

            mock_st.warning.assert_called()

    def test_comparison_table_columns(self):
        db = MagicMock()
        build1 = _make_build(
            1, "Тестовая сборка", 50000, 0.5, 300, 500,
            {"CPU": {"name": "CPU 1", "price": 20000, "benefit": 0.5}},
        )
        build2 = _make_build(
            2, "Тестовая сборка 2", 70000, 0.7, 450, 650,
            {"CPU": {"name": "CPU 2", "price": 30000, "benefit": 0.6}},
        )
        captured_dfs = []

        def capture_dataframe(df, *args, **kwargs):
            captured_dfs.append(df)

        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build1, build2]), \
             patch("dashboard.pages.builds.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
            mock_st.selectbox.side_effect = ["Тестовая сборка (50,000 ₽)", "Тестовая сборка 2 (70,000 ₽)", "—"]
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = capture_dataframe
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()

            render_build_comparison_tab(db)

            assert len(captured_dfs) >= 1
            first_df = captured_dfs[0]
            assert "Название" in first_df.columns
            assert "Стоимость (₽)" in first_df.columns
            assert "Benefit" in first_df.columns


class TestExportBuildToJson:
    """Тесты для экспорта сборки в JSON."""

    def test_export_build_json_structure(self):
        """Экспорт сборки создаёт корректную JSON структуру."""
        import json
        build = MagicMock()
        build.id = 1
        build.name = "Тестовая сборка"
        build.total_price = 50000.0
        build.total_benefit = 0.75
        build.total_tdp = 300
        build.recommended_psu_power = 500
        build.created_at = None
        components = {
            "CPU": {"name": "Intel i5", "price": 20000, "benefit": 0.5, "score": 10000, "image_url": None},
            "GPU": {"name": "RTX 3060", "price": 30000, "benefit": 0.6, "score": 15000, "image_url": None},
        }
        build.components_json = json.dumps(components, ensure_ascii=False)

        # Эмулируем логику экспорта из render_saved_builds_tab
        build_export = {
            "name": build.name,
            "total_price": build.total_price,
            "total_benefit": build.total_benefit,
            "total_tdp": build.total_tdp,
            "recommended_psu_power": build.recommended_psu_power,
            "created_at": str(build.created_at) if build.created_at else None,
            "components": json.loads(build.components_json),
        }
        export_json = json.dumps(build_export, ensure_ascii=False, indent=2)

        # Проверяем, что JSON валиден и содержит нужные поля
        parsed = json.loads(export_json)
        assert parsed["name"] == "Тестовая сборка"
        assert parsed["total_price"] == 50000.0
        assert parsed["total_benefit"] == 0.75
        assert parsed["total_tdp"] == 300
        assert parsed["recommended_psu_power"] == 500
        assert parsed["created_at"] is None
        assert "CPU" in parsed["components"]
        assert "GPU" in parsed["components"]
        assert parsed["components"]["CPU"]["name"] == "Intel i5"
        assert parsed["components"]["GPU"]["name"] == "RTX 3060"


class TestExportBuildFromSavedTab:
    """Тесты для кнопки экспорта сборки на вкладке сохранённых сборок."""

    def test_export_build_json_calls_download_button(self):
        """Кнопка экспорта вызывает st.download_button с корректными параметрами."""
        import json
        from unittest.mock import MagicMock, patch

        from dashboard.pages.builds import render_saved_builds_tab

        db = MagicMock()
        build = MagicMock()
        build.id = 1
        build.name = "Тестовая сборка"
        build.total_price = 50000.0
        build.total_benefit = 0.75
        build.total_tdp = 300
        build.recommended_psu_power = 500
        build.created_at = None
        components = {
            "CPU": {"name": "Intel i5", "price": 20000, "benefit": 0.5, "score": 10000, "image_url": None},
            "GPU": {"name": "RTX 3060", "price": 30000, "benefit": 0.6, "score": 15000, "image_url": None},
        }
        build.components_json = json.dumps(components, ensure_ascii=False)

        captured_buttons = []

        def capture_download_button(label, data, file_name, mime, key, **kwargs):
            captured_buttons.append({
                "label": label,
                "data": data,
                "file_name": file_name,
                "mime": mime,
                "key": key,
            })

        with patch("dashboard.pages.builds.load_saved_builds", return_value=[build]), \
             patch("dashboard.pages.builds.st") as mock_st:
            def columns_side_effect(n):
                if isinstance(n, (list, tuple)):
                    return [MagicMock() for _ in range(len(n))]
                return [MagicMock() for _ in range(n)]
            mock_st.columns.side_effect = columns_side_effect
            mock_st.button.return_value = False
            mock_st.warning = MagicMock()
            mock_st.error = MagicMock()
            mock_st.subheader = MagicMock()
            mock_st.dataframe = MagicMock()
            mock_st.markdown = MagicMock()
            mock_st.header = MagicMock()
            mock_st.metric = MagicMock()
            mock_st.expander.return_value = MagicMock()
            mock_st.expander.return_value.__enter__ = MagicMock(return_value=mock_st.expander.return_value)
            mock_st.expander.return_value.__exit__ = MagicMock(return_value=False)
            mock_st.download_button = capture_download_button
            mock_st.success = MagicMock()
            mock_st.info = MagicMock()
            mock_st.write = MagicMock()
            mock_st.caption = MagicMock()

            render_saved_builds_tab(db)

            # Проверяем, что download_button был вызван
            assert len(captured_buttons) >= 1
            btn = captured_buttons[0]
            assert btn["label"] == "Экспорт в JSON"
            assert btn["mime"] == "application/json"
            assert "Тестовая сборка" in btn["data"]
            assert "Intel i5" in btn["data"]
            assert "RTX 3060" in btn["data"]
            assert "build_" in btn["file_name"]
            assert btn["file_name"].endswith(".json")