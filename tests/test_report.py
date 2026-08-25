import re

from reactwin.configs.config_loader import load_config
from reactwin.reports.report_generator import ReportGenerator
from reactwin.safety.safety_monitor import SafetyMonitor
from reactwin.simulation.reactor import BatchReactor
from reactwin.visualization.plots import plot_conversion_vs_time, plot_heat_terms_vs_time


def test_report_contents_and_files(tmp_path):
    cfg = load_config()
    cfg.report.author = "A <demo> & B"
    cfg.report.output_dir = str(tmp_path)
    cfg.simulation.solver_method = "BDF"
    result = BatchReactor(cfg).run()
    monitor = SafetyMonitor(cfg.safety)
    report = monitor.evaluate(result, cfg.jacket.UA, cfg.jacket.T_jacket, cfg.simulation.t_end)
    plots = {
        "Conversion <A>": plot_conversion_vs_time(result),
        "Heat": plot_heat_terms_vs_time(result),
    }

    generator = ReportGenerator(cfg, result, report, plots)
    markdown = generator.generate_markdown()
    assert "BDF" in markdown and "Radau" not in markdown
    assert f"{result.final_conversion:.2%}" in markdown
    assert "Severity." not in markdown
    for warning in report.warnings:
        assert warning.code in markdown
        assert warning.action in markdown

    first = generator.save()
    assert re.fullmatch(r"reactwin_report_\d{8}_\d{6}.html", first.name)
    html = first.read_text(encoding="utf-8")
    assert html.count("<table>") == 2
    assert html.count("<h4>") == len(report.warnings)
    assert "A &lt;demo&gt; &amp; B" in html
    assert "Conversion &lt;A&gt;" in html
    assert html.count('class="plotly-graph-div"') == 2
    assert not re.search(r"<script[^>]+\bsrc=", html)

    cfg.report.include_plots = False
    second = generator.save()
    assert second != first
    assert first.read_text(encoding="utf-8") == html
    assert "<script" not in second.read_text(encoding="utf-8")
