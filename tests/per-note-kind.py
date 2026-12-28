"""Check opt-in per-note-kind TeX emission and note-reference matching with SaxonC.

Original synthetic fixtures, dedicated to the public domain under CC0-1.0.
"""

import argparse
import copy
from pathlib import Path

from lxml import etree as E
import saxonche

ROOT = Path(__file__).resolve().parents[1]
XSL = "http://www.w3.org/1999/XSL/Transform"
CONF = "http://transpect.io/xml2tex"
NS = {"xsl": XSL, "c": CONF}


def xsl(tag, **attrs):
    return E.Element(f"{{{XSL}}}{tag}", **attrs)


def lower(node):
    """Lower the xml2tex template/rule/param/option/text subset used by note rules."""
    if node.tag == f"{{{CONF}}}template":
        attrs = (
            {"name": node.get("name")}
            if node.get("name")
            else {
                "match": node.get("context"),
                "mode": "xml2tex",
                "priority": node.get("priority", "100"),
            }
        )
        result = xsl("template", **attrs)
    elif node.tag == f"{{{CONF}}}rule":
        kind = node.get("type")
        result = xsl("if", test="true()")
        if kind == "cmd":
            E.SubElement(result, f"{{{XSL}}}text").text = "\\" + node.get("name")
        elif kind == "env":
            E.SubElement(result, f"{{{XSL}}}text").text = f"\\begin{{{node.get('name')}}}"
            for child in node:
                if isinstance(child.tag, str):
                    result.append(lower(child))
            E.SubElement(result, f"{{{XSL}}}text").text = f"\\end{{{node.get('name')}}}"
            return result
    elif node.tag == f"{{{CONF}}}param":
        result = xsl("if", test="true()")
        E.SubElement(result, f"{{{XSL}}}text").text = "{"
        if node.get("select") is not None:
            E.SubElement(result, f"{{{XSL}}}value-of", select=node.get("select"))
        else:
            E.SubElement(result, f"{{{XSL}}}apply-templates", select="node()", mode="#current")
        E.SubElement(result, f"{{{XSL}}}text").text = "}"
        return result
    elif node.tag == f"{{{CONF}}}option":
        result = xsl("if", test="true()")
        E.SubElement(result, f"{{{XSL}}}text").text = "["
        E.SubElement(result, f"{{{XSL}}}value-of", select=node.get("select"))
        E.SubElement(result, f"{{{XSL}}}text").text = "]"
        return result
    elif node.tag == f"{{{CONF}}}text":
        result = xsl("if", test="true()")
        if node.get("select") is not None:
            E.SubElement(result, f"{{{XSL}}}value-of", select=node.get("select"))
        else:
            E.SubElement(result, f"{{{XSL}}}apply-templates", select="node()", mode="#current")
        return result
    else:
        assert not node.tag.startswith(f"{{{CONF}}}"), E.tostring(node)
        result = E.Element(node.tag, **dict(node.attrib))
        result.text = node.text
    for child in node:
        if isinstance(child.tag, str):
            result.append(lower(child))
    return result


def build_stylesheet(config_path: Path) -> str:
    config = E.parse(str(config_path)).getroot()
    sheet = E.fromstring(
        r"""<xsl:stylesheet version="2.0"
      xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
      xmlns:dbk="http://docbook.org/ns/docbook"
      xmlns:css="http://www.w3.org/1996/css"
      xmlns:xs="http://www.w3.org/2001/XMLSchema"
      xmlns:tr="http://transpect.io"
      xmlns:xml2tex="http://transpect.io/xml2tex">
      <xsl:output method="text"/>
      <xsl:key name="item-by-linkend" match="*[@linkend]" use="@linkend"/>
      <xsl:variable name="root" select="/"/>
      <xsl:variable name="main-lang" select="'en'"/>
      <xsl:variable name="name-for-Tex-PI" select="'tex'"/>
      <xsl:variable name="endnotes-heading-style" select="'^endnotes-heading$'"/>
      <xsl:variable name="xml2tex:show-chapter-endnotes-headings-in-toc" select="false()"/>
      <xsl:variable name="xml2tex:show-chapter-endnotes-headings-in-pdf-bookmarks" select="false()"/>
      <xsl:variable name="xml2tex:show-book-endnotes-heading-in-toc" select="false()"/>
      <xsl:variable name="xml2tex:show-book-endnotes-heading-in-pdf-bookmarks" select="false()"/>
      <xsl:function name="tr:heading-level" as="xs:string">
        <xsl:param name="ctx" as="element(*)"/>
        <xsl:sequence select="'section'"/>
      </xsl:function>
      <xsl:template match="dbk:footnote" mode="xml2tex" priority="1">
        <xsl:text>\footnote{</xsl:text><xsl:apply-templates mode="#current"/><xsl:text>}</xsl:text>
      </xsl:template>
      <xsl:template match="dbk:footnote/dbk:para[1]/dbk:phrase[@role eq 'hub:identifier'][1]//text()[1]"
                    mode="xml2tex" priority="5">
        <xsl:value-of select="replace(., '^[\d*†‡§i\s]+\.?\s*', '', 'i')"/>
      </xsl:template>
      <xsl:template match="dbk:chapter" mode="xml2tex" priority="10">
        <xsl:text>[CH:</xsl:text><xsl:apply-templates mode="#current"/>
        <xsl:call-template name="create-printnotes"><xsl:with-param name="context" select="."/></xsl:call-template>
        <xsl:text>]</xsl:text>
      </xsl:template>
      <xsl:template match="*" mode="xml2tex" priority="-100">
        <xsl:apply-templates mode="#current"/>
      </xsl:template>
      <xsl:template match="/">
        <xsl:text>###OPTS###</xsl:text>
        <xsl:value-of select="xml2tex:determine-footnote-options($pubtype, $notes-type, $notes-per-chapter, $endnotes-with-chapter)"/>
        <xsl:text>###PKG###</xsl:text>
        <xsl:call-template name="note-preamble-settings"/>
        <xsl:text>###BODY###</xsl:text>
        <xsl:apply-templates select="/*" mode="xml2tex"/>
        <xsl:text>###BACK###</xsl:text>
        <xsl:call-template name="emit-back"/>
      </xsl:template>
    </xsl:stylesheet>""".encode("utf-8")
    )

    param_names = {
        "pubtype",
        "notes-type",
        "notes-per-chapter",
        "notes-per-chapter-notoc",
        "endnotes-with-chapter",
        "per-note-kind",
        "footnotes-per-chapter",
        "endnotes-per-chapter",
        "endnote-placement",
        "endnotes-heading",
        "footnote-num-fmt",
        "endnote-num-fmt",
        "footnote-num-start",
        "endnote-num-start",
    }
    for p in config.xpath("xsl:param", namespaces=NS):
        if p.get("name") in param_names:
            sheet.append(copy.deepcopy(p))

    for var_name in ("link-refs", "anchor-ids", "anchor-digits"):
        for v in config.xpath(f'xsl:variable[@name="{var_name}"]', namespaces=NS):
            sheet.append(copy.deepcopy(v))

    for fn_name in ("xml2tex:determine-footnote-options", "xml2tex:note-counter-format"):
        for fn in config.xpath(f'xsl:function[@name="{fn_name}"]', namespaces=NS):
            sheet.append(copy.deepcopy(fn))

    preamble_tmpl = config.xpath('xsl:template[@name="note-preamble-settings"]', namespaces=NS)
    if preamble_tmpl:
        sheet.append(copy.deepcopy(preamble_tmpl[0]))
    else:
        sheet.append(xsl("template", name="note-preamble-settings"))

    back_el = config.find(f"{{{CONF}}}back")
    back_tmpl = xsl("template", name="emit-back")
    for child in back_el:
        if isinstance(child.tag, str):
            back_tmpl.append(lower(child))
    sheet.append(back_tmpl)

    for tmpl in config.findall(f"{{{CONF}}}template"):
        ctx = tmpl.get("context", "")
        name = tmpl.get("name", "")
        if (
            name == "create-printnotes"
            or ctx == "dbk:footnote"
            or ctx.startswith("dbk:footnote[")
            or ctx == "dbk:footnote/*[not(self::dbk:anchor)][1]"
            or ctx == "dbk:footnote/dbk:para"
            or "dbk:footnote" in ctx and ("dbk:title" in ctx or "dbk:figure" in ctx or "hub:identifier" in ctx)
            or ctx == "dbk:link[@linkend]"
            or ctx.startswith("dbk:anchor[@role")
        ):
            sheet.append(lower(tmpl))

    for tmpl in config.xpath('xsl:template[@match="dbk:footnote"]', namespaces=NS):
        sheet.append(copy.deepcopy(tmpl))

    return E.tostring(sheet, encoding="unicode")


FIXTURE = """<hub xmlns="http://docbook.org/ns/docbook" xml:lang="en">
  <chapter>
    <para>Alpha<footnote><anchor xml:id="fn-a"/><para><phrase role="hub:identifier">a</phrase> Footnote alpha.</para></footnote>
      repeat <link linkend="fn-a"><superscript role="FootnoteReference">a</superscript></link>
      sym <footnote><anchor xml:id="fn-s"/><para><phrase role="hub:identifier">*</phrase> Footnote star.</para></footnote>
      repeat <link linkend="fn-s"><superscript role="FootnoteReference">*</superscript></link>
      literal <link linkend="fn-a">42</link>
      mixed <link linkend="fn-a" role="FootnoteReference">see a</link>.</para>
    <para>Beta<footnote role="endnote"><anchor xml:id="en-1"/><para><phrase role="hub:identifier">iv</phrase> Endnote four.</para></footnote>
      repeat <link linkend="en-1"><superscript role="EndnoteReference">iv</superscript></link>.</para>
    <figure><para>Fig<footnote role="endnote"><para><phrase role="hub:identifier">v</phrase> Fig endnote.</para></footnote></para></figure>
  </chapter>
  <chapter>
    <para>Gamma<footnote role="endnote"><para><phrase role="hub:identifier">vi</phrase> Endnote six.</para></footnote>.</para>
  </chapter>
</hub>"""


def run_case(proc, exe, params):
    cloned = exe.clone()
    for k, v in params.items():
        cloned.set_parameter(k, proc.make_string_value(v))
    doc = proc.parse_xml(xml_text=FIXTURE)
    out = cloned.transform_to_string(xdm_node=doc)
    parsed = {}
    markers = ("OPTS", "PKG", "BODY", "BACK")
    for i, name in enumerate(markers):
        start = out.index(f"###{name}###") + len(f"###{name}###")
        end = out.index(f"###{markers[i + 1]}###") if i + 1 < len(markers) else len(out)
        parsed[name] = out[start:end]
    return parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "xml2tex/latex.conf.xml")
    args = parser.parse_args()
    xsl_text = build_stylesheet(args.config)
    with saxonche.PySaxonProcessor(license=False) as proc:
        exe = proc.new_xslt30_processor().compile_stylesheet(stylesheet_text=xsl_text)

        # 1. Default mode unchanged for note emission & options; alphabetic/symbol NoteRef still supported cleanly
        default_res = run_case(proc, exe, {})
        assert default_res["OPTS"] == "", default_res
        assert "\\endnote{" not in default_res["BODY"], default_res
        assert "\\printnotes" not in default_res["BACK"], default_res
        assert "{42}" in default_res["BODY"], default_res
        assert "see a" in default_res["BODY"], default_res

        # 2. Dual-stream docEnd, headingless default, lowerLetter footnotes + lowerRoman endnotes
        dual_doc = run_case(
            proc,
            exe,
            {
                "per-note-kind": "yes",
                "footnotes-per-chapter": "yes",
                "endnotes-per-chapter": "no",
                "endnote-placement": "docEnd",
                "footnote-num-fmt": "lowerLetter",
                "endnote-num-fmt": "lowerRoman",
                "endnote-num-start": "4",
            },
        )
        assert ",dualnotes" in dual_doc["OPTS"], dual_doc
        assert ",resetfootnotesperchapter" in dual_doc["OPTS"], dual_doc
        assert ",resetendnotesperchapter" not in dual_doc["OPTS"], dual_doc
        assert "\\renewcommand*{\\thefootnote}{\\alph{footnote}}" in dual_doc["PKG"], dual_doc
        assert "\\renewcommand*{\\theendnote}{\\roman{endnote}}" in dual_doc["PKG"], dual_doc
        assert "\\AtBeginDocument{\\setcounter{endnote}{3}}" in dual_doc["PKG"], dual_doc
        assert "\\footnote{\\hypertarget{ref-01}{}\\label{note-ref-1}" in dual_doc["BODY"], dual_doc
        assert "{\\endnote{\\hypertarget{ref-03}{}\\label{note-ref-3}" in dual_doc["BODY"], dual_doc
        assert "{{\\endnote{" not in dual_doc["BODY"], dual_doc
        assert "\\protect\\endnote{" in dual_doc["BODY"], dual_doc
        # Stripped hub:identifier must not leak 'a' or 'v' into note text.
        assert "a Footnote alpha." not in dual_doc["BODY"], dual_doc
        assert "v Endnote four." not in dual_doc["BODY"], dual_doc
        assert "Footnote alpha." in dual_doc["BODY"], dual_doc
        assert "Endnote four." in dual_doc["BODY"], dual_doc
        # Broadened automatic note references resolve for lowerLetter, chicago, and lowerRoman.
        assert "\\ref*{note-ref-1}" in dual_doc["BODY"], dual_doc
        assert "\\ref*{note-ref-2}" in dual_doc["BODY"], dual_doc
        assert "\\ref*{note-ref-3}" in dual_doc["BODY"], dual_doc
        # Explicit literal / mixed text links remain unchanged.
        assert "{42}" in dual_doc["BODY"], dual_doc
        assert "see a" in dual_doc["BODY"], dual_doc
        # Headingless separator + \printnotes at document end, no hardcoded German/English heading.
        assert "\\printnotes" in dual_doc["BACK"], dual_doc
        assert "\\tpTitle{" not in dual_doc["BACK"], dual_doc
        assert "\\printnotes" not in dual_doc["BODY"], dual_doc

        # 3. sectEnd placement with optional custom heading and independent endnote reset
        dual_sect = run_case(
            proc,
            exe,
            {
                "per-note-kind": "yes",
                "footnotes-per-chapter": "no",
                "endnotes-per-chapter": "yes",
                "endnote-placement": "sectEnd",
                "endnotes-heading": "Endnotes",
            },
        )
        assert ",dualnotes" in dual_sect["OPTS"], dual_sect
        assert ",resetfootnotesperchapter" not in dual_sect["OPTS"], dual_sect
        assert ",resetendnotesperchapter" in dual_sect["OPTS"], dual_sect
        assert dual_sect["BODY"].count("\\printnotes") == 2, dual_sect
        assert "\\tpTitle{Endnotes}" in dual_sect["BODY"], dual_sect
        assert "\\printnotes" not in dual_sect["BACK"], dual_sect

    print("PASS per-note-kind regression (default, docEnd headingless, sectEnd headed)")


if __name__ == "__main__":
    main()
