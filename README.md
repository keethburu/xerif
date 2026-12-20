# xerif

**xerif** is an open-source automated typesetting system. It is based on XML
and TeX and is designed for the production of high-quality print and digital
publications.

xerif converts structured manuscripts into professionally typeset publications,
combining the flexibility of XML workflows with the typographic quality of TeX.
It is particularly suited for complex publications containing extensive
footnotes, mathematical formulas, tables, indexes, multilingual content, and
sophisticated layouts.

## Overview

A typical transpect pipeline including xerif would look like this:

```
Manuscript
   |
   | Word / XML / TeX / Markdown
   v
transpect conversion
   |
   v
   +--> Hub XML
   +--> HTML
   +--> XML (client-specific)
   |
   v
transpect conversion (xml2tex)
   |
   v
   +--> TeX (CoCoTeX)
   |
   v
typesetting (LuaTeX)
   |
   +--> PDF/X/UA
   |
   v
Validation (XML with Schematron/RelaxNG, PDF/UA with VeraPDF)
   |
   +--> HTML report
```

xerif uses the transpect framework for XML processing and workflow
orchestration. XProc pipelines coordinate the processing steps, XSLT performs
the transformations, and Schematron/Relax NG are used for validation.

## Features

### Professional typesetting

xerif handles complex publishing requirements out of the box:

- Long footnotes and endnotes
- Multi-page tables
- Complex figure layouts
- Mathematical formulas
- Indexes and registers
- Bibliographies
- Cross references and hyperlinks
- Automatic tables of contents and lists
- Professional page breaking and pagination

Styled external-link text preserves ancestor styling, inherited language and
index range references while retaining link escaping and line breaks.

In ordinary body content, a Hub `br` immediately after a block figure is ignored
when the figure has already ended the paragraph. Inline line breaks still apply,
including after text following a figure. See the
[local rendering regression](tests/integration/README.md) for verification.

For automatic note references and diagnostics requiring publication review, see
the [supported reference semantics](tests/README.md#supported-reference-semantics).

### Accessibility

xerif includes support for accessible PDF production:

- PDF/UA output
- PDF tagging
- Alternative texts
- Metadata for assistive technologies

For the pinned language-regression toolchain's current limits, see the
[measured accessibility limit](tests/title-language/README.md#measured-accessibility-limit).

### Multilingual publishing

Thanks to Unicode, OpenType fonts, and advanced hyphenation support,
xerif supports many writing systems, including Latin-based languages,
Arabic, Hebrew, Chinese, Japanese, and Korean.

In Hub XML, a chapter title or subtitle with its own `xml:lang` uses the
corresponding Babel language in the body and when reused in running heads and
the table of contents. If the converter has no mapping for the language code,
the heading uses the surrounding language. Headings without their own `xml:lang`
retain the existing language inheritance.

After a chapter directly under the book or Hub root selects a mapped language,
Xerif restores the root language before an explicitly unmapped or blank next
chapter, as it does before an untagged one. For example, an English chapter in
a German book does not leave a following `xml:lang="lv"` chapter in English.
This does not add Latvian support or change the language rules for nested
chapters, sections, appendices, or phrases. See the
[chapter transition regression](tests/README.md#chapter-language-transitions).

In body headings, running headings, and both standard and customer
table-of-contents entries (for headings with an explicit `xml:lang` as well as
headings inheriting their language), a nonblank inline `phrase` with its own
mapped `xml:lang` retains that language when it differs from the active
enclosing language. This also applies inside styled superscripts, subscripts,
and distinct external or internal link labels.
Literal URL and email labels keep their native rendering and language handling;
inside a language-tagged phrase, their explicit nested language overrides remain
active. Footnote paragraphs honor their own `xml:lang` and nested phrase
overrides, including in link labels. Notes are omitted from running heads and
TOCs.
See the [language regression](tests/title-language/README.md) and
[inline heading language checks](tests/README.md#inline-heading-language) for
verification details.

### Multiple input and output formats

Supported input formats include:

- Microsoft Word
- XML (DocBook, JATS/BITS, TEI, customer-specific XML)
- TeX
- Markdown

Output formats include:

- PDF
- XML
- EPUB
- HTML

The HTML publication template uses the input XHTML head's nonblank title when
available and falls back to the title-page text. It preserves root attributes
such as `xml:lang` and `dir`. Standalone XHTML omits the root `xml:base`,
absolute root `srcpath` values, and `source-dir-uri` metadata. Place linked
files and images according to their paths relative to the exported XHTML.
Validation reports use the source directory to match diagnostics and remove its
prefix from generated fallback locators.

## Technology

xerif is built around several open-source technologies:

- **transpect** – XML publishing framework and pipeline engine
- **XProc** – workflow orchestration
- **XSLT** – XML transformation
- **Schematron / Relax NG** – validation
- **xml2tex** – XML to TeX conversion
- **CocoTeX** – LuaTeX framework for professional books and journals
- **LuaTeX** – typesetting engine

The XML content is transformed into Hub XML and then converted into CocoTeX
syntax. Formatting is controlled through TeX style files rather than being
embedded directly into the generated TeX code, allowing reusable layouts for
publishers, imprints, series, and individual publications.

## Configuration

xerif uses the [transpect configuration cascade](https://transpect.github.io/tutorial.html#cascade) mechanism. This allows
publishers to define:

- Custom document templates
- Individual layouts
- Series-specific styles
- Publisher-specific rules
- Output configurations

without modifying the core processing pipelines. Usually you would want to store a client-specific configuration here:

```
a9s/common/ (this xerif repository)
  ├── (...)
a9s/my-client/
  ├── evolve-hub/ configuration for Hub preprocessing
  ├── xml2tex/ xml2tex configuration file
  ├── latex-oops CoCoTeX framework, typically included as submodule
```

Please see the [xml2tex README](https://github.com/transpect/xml2tex#configuration) on how to configure the xml2tex configuration.

The built-in XML2TeX mapping defaults `notes-type` to `footnotes` and
`notes-per-chapter` to `no` when those parameters are omitted. For endnotes, set
`notes-type=endnotes`.

## Lightweight checks

Pull requests and pushes to `main` run a three-minute-bounded XML syntax check
using Python 3's standard library. Run the same checks locally from this repository:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_xml.py
```

The checker parses tracked `.xml`, `.xsl`, `.xpl`, `.xhtml`, `.xmp`, `.xsd`,
`.rng`, and `.sch` files for well-formedness without resolving external resources.
Stage new XML sources before running it locally so that Git includes them.
Pass explicit file paths to check individual files, including untracked ones.
The tests also require malformed configuration and stylesheet fixtures to fail
that same command.

The separate five-minute heading regression job validates the complete mapping
against the pinned installed XML2TeX schema and executes focused heading
transformations and negative controls; see [the test instructions](tests/README.md#heading-configuration-schema-regression).
Rendering, corpus comparisons, and container-image builds remain local acceptance
checks; GitHub Actions does not run them.

