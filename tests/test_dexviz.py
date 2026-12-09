"""Tests for skills/dex-dataviz/scripts/dexviz.py, the visual language helper.

Covers the choice of colour scheme by number of series, the nightfall halves,
the text each renderer is given, the checker for colours and typefaces outside
the language, and the `render` command with stand-in programs. Tests that draw
are skipped when matplotlib is not installed.
"""

import importlib.util
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "dex-dataviz" / "scripts" / "dexviz.py"
_spec = importlib.util.spec_from_file_location("dexviz", SCRIPT)
dexviz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dexviz)

HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


def luminance(color: str) -> float:
    """Relative luminance of `#RRGGBB` as sRGB defines it, 0 (black) to 1 (white)."""
    def linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


def run_main(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = dexviz.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class TestSeriesColors(unittest.TestCase):
    def test_up_to_seven_series_take_bright_in_tols_order(self):
        self.assertEqual(dexviz.series_colors(3), ["#4477AA", "#EE6677", "#228833"])
        self.assertEqual(dexviz.series_colors(7), list(dexviz.BRIGHT.values()))

    def test_the_eighth_series_is_black(self):
        colors = dexviz.series_colors(8)
        self.assertEqual(colors[:7], list(dexviz.BRIGHT.values()))
        self.assertEqual(colors[7], "#000000")

    def test_nine_to_twelve_take_banded_12_and_do_not_mix_schemes(self):
        self.assertEqual(dexviz.series_colors(9), list(dexviz.BANDED12[:9]))
        self.assertEqual(dexviz.series_colors(12), list(dexviz.BANDED12))

    def test_thirteen_to_twenty_take_banded_20(self):
        self.assertEqual(dexviz.series_colors(13), list(dexviz.BANDED20[:13]))
        self.assertEqual(dexviz.series_colors(20), list(dexviz.BANDED20))

    def test_more_than_twenty_or_fewer_than_one_is_refused(self):
        with self.assertRaisesRegex(ValueError, "small multiples"):
            dexviz.series_colors(21)
        with self.assertRaises(ValueError):
            dexviz.series_colors(0)

    def test_groups_get_one_hue_band_each(self):
        self.assertEqual(dexviz.grouped_colors([2, 3]),
                         [list(dexviz.BANDED12[0:2]), list(dexviz.BANDED12[3:6])])
        self.assertEqual(dexviz.grouped_colors([4, 1])[1], [dexviz.BANDED20[5]])

    def test_groups_beyond_the_bands_are_refused(self):
        for sizes in ([1, 1, 1, 1, 1], [6], [0, 2], []):
            with self.assertRaises(ValueError, msg=sizes):
                dexviz.grouped_colors(sizes)


class TestSchemes(unittest.TestCase):
    def test_every_banded_colour_has_its_own_grey_value(self):
        # Tol's stated property of the banded schemes; a mistyped digit breaks it.
        for scheme in (dexviz.BANDED12, dexviz.BANDED20):
            greys = sorted(luminance(c) for c in scheme)
            gaps = [b - a for a, b in zip(greys, greys[1:])]
            self.assertGreater(min(gaps), 0.005, scheme)

    def test_each_nightfall_half_runs_light_to_dark(self):
        for kind in ("warm", "cool"):
            values = [luminance(c) for c in dexviz.nightfall_colors(kind)]
            self.assertEqual(values, sorted(values, reverse=True), kind)
            self.assertEqual(len(values), 9)

    def test_the_halves_meet_at_the_pale_centre(self):
        self.assertEqual(dexviz.nightfall_colors("warm")[0], "#ECEADA")
        self.assertEqual(dexviz.nightfall_colors("cool")[0], "#ECEADA")
        self.assertEqual(dexviz.nightfall_colors("cool")[-1], dexviz.NIGHTFALL[0])
        self.assertEqual(dexviz.nightfall_colors(), list(dexviz.NIGHTFALL))

    def test_unknown_nightfall_kind_is_refused(self):
        with self.assertRaises(ValueError):
            dexviz.nightfall_colors("rainbow")

    def test_figure_sizes(self):
        self.assertEqual(dexviz.figsize("single"), (3.5, 3.5 * 0.62))
        self.assertEqual(dexviz.figsize("double", 0.5), (7.0, 3.5))
        self.assertEqual(dexviz.figsize(4, 1.0), (4.0, 4.0))


class TestTokens(unittest.TestCase):
    def test_json_holds_every_scheme(self):
        data = json.loads(dexviz.tokens("json"))
        self.assertEqual(data["bright"]["blue"], "#4477AA")
        self.assertEqual(len(data["banded12"]), 12)
        self.assertEqual(len(data["banded20"]), 20)
        self.assertEqual(len(data["nightfall"]), 17)
        self.assertEqual(data["serif"][0], "Latin Modern Roman")

    def test_css_defines_variables_and_passes_the_check(self):
        css = dexviz.tokens("css")
        self.assertIn("--dex-blue: #4477AA;", css)
        self.assertIn("--dex-pale-green: #CCDDAA;", css)
        self.assertIn('"Latin Modern Roman"', css)
        self.assertEqual(dexviz.check_text(css), [])

    def test_dot_defaults_pass_the_check_and_set_the_typeface(self):
        dot = dexviz.tokens("dot")
        self.assertIn('fontname="Latin Modern Roman"', dot)
        self.assertIn("penwidth=0.8", dot)
        self.assertEqual(dexviz.check_text(dot), [])

    def test_mermaid_config_is_json_in_the_language(self):
        text = dexviz.tokens("mermaid")
        config = json.loads(text)
        self.assertEqual(config["theme"], "base")
        self.assertEqual(config["themeVariables"]["lineColor"], "#000000")
        self.assertEqual(dexviz.check_text(text), [])

    def test_unknown_format_is_refused(self):
        with self.assertRaises(ValueError):
            dexviz.tokens("yaml")


class TestCheck(unittest.TestCase):
    def test_language_colours_pass_in_either_case_and_short_form(self):
        self.assertEqual(dexviz.check_text('fill="#4477aa" stroke="#000" x="#FFF" y="#D9070D"'), [])

    def test_a_colour_outside_the_language_is_reported_once(self):
        findings = dexviz.check_text('a="#1F77B4" b="#1f77b4" c="#4477AA"')
        self.assertEqual(findings, ["colour #1F77B4 is not in the language"])

    def test_a_blend_of_two_neighbouring_nightfall_colours_passes(self):
        # Halfway between #DEE6E7 and #ECEADA, as a continuous colour map draws it.
        self.assertTrue(dexviz.on_nightfall("#E5E8E1"))
        self.assertEqual(dexviz.check_text('fill="#E5E8E1"'), [])

    def test_a_colour_near_but_off_the_gradient_is_reported(self):
        self.assertFalse(dexviz.on_nightfall("#E5E8D0"))
        self.assertFalse(dexviz.on_nightfall("#808080"))

    def test_a_typeface_that_is_not_computer_modern_is_reported(self):
        self.assertEqual(dexviz.check_text('<text font-family="Helvetica, Arial">x</text>'),
                         ["typeface 'helvetica' is not Computer Modern"])
        self.assertEqual(dexviz.check_text('node [fontname="Inter"];'),
                         ["typeface 'inter' is not Computer Modern"])
        self.assertEqual(dexviz.check_text('{"fontFamily": "trebuchet ms, verdana"}'),
                         ["typeface 'trebuchet ms' is not Computer Modern"])

    def test_computer_modern_names_and_css_variables_pass(self):
        ok = ('font-family: "Latin Modern Roman", serif; font-family: var(--dex-serif);'
              ' fontname="CMU Serif" font-family="cmtt10"')
        self.assertEqual(dexviz.check_text(ok), [])

    def test_exit_status_is_0_clean_1_findings_2_unreadable(self):
        with tempfile.TemporaryDirectory() as tmp:
            good, bad, odd = Path(tmp, "a.dot"), Path(tmp, "b.svg"), Path(tmp, "c.png")
            good.write_text('digraph { a [color="#4477AA"]; }', encoding="utf-8")
            bad.write_text('<svg><rect fill="#123456"/></svg>', encoding="utf-8")
            odd.write_bytes(b"\x89PNG")
            code, out, _ = run_main("check", str(good))
            self.assertEqual((code, out), (0, "dexviz: no findings (1 file(s))\n"))
            code, out, _ = run_main("check", str(good), str(bad))
            self.assertEqual(code, 1)
            self.assertIn(f"{bad}: colour #123456 is not in the language", out)
            self.assertIn("1 finding(s) in 2 file(s)", out)
            self.assertEqual(run_main("check", str(odd))[0], 2)
            self.assertEqual(run_main("check", str(Path(tmp, "missing.svg")))[0], 2)


STAND_IN = """#!{python}
import sys
data = sys.stdin.buffer.read()
sys.stdout.buffer.write(("{name} " + " ".join(sys.argv[1:]) + "\\n").encode() + data)
"""


class TestRender(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self._path = os.environ["PATH"]
        os.environ["PATH"] = str(self.bin)

    def tearDown(self):
        os.environ["PATH"] = self._path
        self._tmp.cleanup()

    def stand_in(self, name: str) -> None:
        path = self.bin / name
        path.write_text(STAND_IN.format(python=sys.executable, name=name), encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def test_graphviz_source_gets_the_defaults_before_its_own_attributes(self):
        self.stand_in("dot")
        self.stand_in("rsvg-convert")
        source = self.tmp / "g.dot"
        source.write_text('digraph g { a [fontname="Mine"]; }', encoding="utf-8")
        outputs = dexviz.render(source, self.tmp / "out")
        self.assertEqual([p.name for p in outputs], ["g.svg", "g.pdf", "g.png"])
        svg = outputs[0].read_text(encoding="utf-8")
        self.assertTrue(svg.startswith("rsvg-convert -f svg\ndot -Tsvg\n"))
        self.assertLess(svg.index('fontname="Latin Modern Roman"'), svg.index('fontname="Mine"'))
        self.assertTrue(svg.rstrip().endswith('a [fontname="Mine"]; }'))
        self.assertTrue(outputs[2].read_text(encoding="utf-8").startswith("rsvg-convert -f png -z 3\n"))

    def test_a_missing_program_is_exit_status_2_and_names_the_program(self):
        source = self.tmp / "g.dot"
        source.write_text("digraph g { a; }", encoding="utf-8")
        code, _, err = run_main("render", str(source))
        self.assertEqual(code, 2)
        self.assertIn("`dot` is not installed", err)
        self.stand_in("dot")
        code, _, err = run_main("render", str(source))
        self.assertEqual(code, 2)
        self.assertIn("`rsvg-convert` is not installed", err)

    def test_a_program_that_fails_is_exit_status_2_with_its_message(self):
        failing = self.bin / "dot"
        failing.write_text(f"#!{sys.executable}\nimport sys\nsys.stderr.write('syntax error in line 1')\n"
                           "sys.exit(1)\n", encoding="utf-8")
        failing.chmod(failing.stat().st_mode | stat.S_IXUSR)
        source = self.tmp / "g.gv"
        source.write_text("digraph g { a; }", encoding="utf-8")
        code, _, err = run_main("render", str(source))
        self.assertEqual(code, 2)
        self.assertIn("syntax error in line 1", err)

    def test_render_warns_when_computer_modern_is_not_installed(self):
        self.stand_in("dot")
        self.stand_in("rsvg-convert")
        source = self.tmp / "g.dot"
        source.write_text("digraph g { a; }", encoding="utf-8")
        code, _, err = run_main("render", str(source))
        self.assertEqual(code, 0)
        self.assertIn("WARNING: could not confirm", err)
        fc_list = self.bin / "fc-list"
        for families, expected in (("Inter\nDejaVu Serif\n", "WARNING: no Computer Modern typeface"),
                                   ("Inter\nCMU Serif\n", "")):
            fc_list.write_text(f"#!{sys.executable}\nprint({families!r})\n", encoding="utf-8")
            fc_list.chmod(fc_list.stat().st_mode | stat.S_IXUSR)
            code, _, err = run_main("render", str(source))
            self.assertEqual(code, 0)
            self.assertIn(expected, err)
            self.assertEqual(bool(err), bool(expected))

    def test_other_suffixes_and_braceless_graphs_are_refused(self):
        text = self.tmp / "notes.txt"
        text.write_text("x", encoding="utf-8")
        self.assertEqual(run_main("render", str(text))[0], 2)
        empty = self.tmp / "e.dot"
        empty.write_text("graph", encoding="utf-8")
        code, _, err = run_main("render", str(empty))
        self.assertEqual(code, 2)
        self.assertIn("no '{' found", err)

    def test_mermaid_is_drawn_with_the_language_as_its_configuration(self):
        mmdc = self.bin / "mmdc"
        mmdc.write_text(
            f"#!{sys.executable}\nimport json, sys\nargs = sys.argv[1:]\n"
            "config = json.load(open(args[args.index('-c') + 1]))\n"
            "open(args[args.index('-o') + 1], 'w').write(config['themeVariables']['lineColor'] + ' ' + ' '.join("
            "a for a in args if a in ('-s', '-f', '3')))\n", encoding="utf-8")
        mmdc.chmod(mmdc.stat().st_mode | stat.S_IXUSR)
        source = self.tmp / "seq.mmd"
        source.write_text("sequenceDiagram\n  A->>B: hi\n", encoding="utf-8")
        svg, pdf, png = dexviz.render(source)
        self.assertEqual(svg.read_text(), "#000000 ")
        self.assertEqual(pdf.read_text(), "#000000 -f")
        self.assertEqual(png.read_text(), "#000000 -s 3")


@unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is not installed")
class TestMatplotlib(unittest.TestCase):
    def run_script(self, body: str) -> subprocess.CompletedProcess:
        # A fresh interpreter, so that the settings do not leak between tests.
        code = (f"import sys; sys.path.insert(0, {str(SCRIPT.parent)!r})\n"
                "import matplotlib; matplotlib.use('Agg')\n"
                "import matplotlib.pyplot as plt, dexviz\n" + body)
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)

    def test_apply_sets_type_cycle_and_colour_map(self):
        done = self.run_script(
            "dexviz.apply()\nr = matplotlib.rcParams\n"
            "print(r['font.serif'][0], r['mathtext.fontset'], r['image.cmap'], r['font.size'])\n"
            "cycle = list(r['axes.prop_cycle'])\n"
            "print(cycle[0]['color'], cycle[1]['color'], cycle[1]['linestyle'] != '-', len(cycle))\n"
            "dexviz.apply('slide'); print(round(r['font.size'], 1))\n"
            "print(matplotlib.colors.to_hex(matplotlib.colormaps['nightfall_warm'](1.0)))\n")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines(), [
            "Latin Modern Roman cm nightfall 9.0", "#4477AA #EE6677 True 7", "14.4", "#a01813"])

    def test_apply_refuses_an_unknown_context(self):
        done = self.run_script("dexviz.apply('poster')\n")
        self.assertIn("unknown context 'poster'", done.stderr)

    def test_stepped_nightfall_keeps_the_ends_and_the_centre(self):
        done = self.run_script(
            "c = dexviz.nightfall(steps=9)\n"
            "print(c.N, *[matplotlib.colors.to_hex(c(i)) for i in (0, 4, 8)])\n"
            "print(matplotlib.colors.to_hex(dexviz.nightfall().get_bad()))\n")
        self.assertEqual(done.stdout.splitlines(), ["9 #125a56 #eceada #a01813", "#ffffff"], done.stderr)
        self.assertIn("at least 2 steps", self.run_script("dexviz.nightfall(steps=1)\n").stderr)

    def test_save_writes_each_format_and_its_svg_passes_the_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = self.run_script(
                "dexviz.apply()\nfig, ax = plt.subplots(figsize=dexviz.figsize())\n"
                "for k in range(7): ax.plot([0, 1], [k, k + 1])\n"
                "ax.imshow([[-1, 0], [0.3, 1]])\nax.set_xlabel(r'Time $t$ (s)')\n"
                f"print(*[p.name for p in dexviz.save(fig, {tmp!r} + '/sub/fig')])\n")
            self.assertEqual(done.stdout.strip(), "fig.pdf fig.svg fig.png", done.stderr)
            self.assertEqual(run_main("check", str(Path(tmp, "sub", "fig.svg")))[0], 0)

    def test_save_refuses_a_character_the_typeface_cannot_draw(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = self.run_script(
                "dexviz.apply()\nfig, ax = plt.subplots()\nax.set_title('bad \\ue123 glyph')\n"
                f"dexviz.save(fig, {tmp!r} + '/fig')\n")
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("between dollar signs", done.stderr)


if __name__ == "__main__":
    unittest.main()
