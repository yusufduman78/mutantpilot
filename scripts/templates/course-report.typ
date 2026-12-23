// Gazi FBE English thesis template, adapted for a multi-author course report.
// https://fbe.gazi.edu.tr/view/page/157656

#let report(title, authors, subtitle, abstract, ozet, body) = {
  set document(title: title, author: authors)
  set text(font: "Times New Roman", size: 12pt, lang: "en")
  set par(justify: true, first-line-indent: 0pt, leading: 0.85em, spacing: 1.25em)
  set page(paper: "a4", margin: (top: 30mm, bottom: 20mm, left: 27.5mm, right: 27.5mm))
  set heading(numbering: "1.1.")
  show link: it => it
  show raw: set text(font: "Courier New", size: 8.5pt)
  show raw.where(block: true): set block(breakable: true)
  set table(inset: (x: 3pt, y: 4pt), stroke: 0.4pt)
  show table: set text(size: 9pt)
  show table: set par(justify: false, leading: 0.4em, spacing: 0.4em)
  set figure(gap: 12pt, placement: none)
  show figure.caption: set text(size: 11pt)
  show figure.caption: set par(justify: false, leading: 0.45em)
  show figure.caption: set align(left)
  show figure.where(kind: table): set figure.caption(position: top)
  show figure.where(kind: table): set block(breakable: false)
  show figure.where(kind: image): set figure.caption(position: bottom)
  show figure.where(kind: image): set block(breakable: false)

  // Cover follows the institutional title-page order, with the actual course
  // identification in place of the degree and thesis approval fields.
  align(center)[
    #v(20mm)
    #text(weight: "bold", upper(title))
    #v(30mm)
    #for author in authors { [#author#linebreak()] }
    #v(30mm)
    COURSE REPORT
    #linebreak()
    #subtitle
    #v(22mm)
    GAZİ UNIVERSITY
    #v(40mm)
    DECEMBER 2026
  ]
  pagebreak()

  // No fabricated approval or ethics signatures. Front matter uses roman
  // numbering, followed by a fresh Arabic sequence for the report body.
  counter(page).update(1)
  set page(numbering: "i", number-align: top + right, header-ascent: 33%, header: context {
    let n = counter(page).get().first()
    align(if calc.odd(n) { right } else { left })[
      #text(10pt, numbering("i", n))
    ]
  }, footer: none)
  let front-heading(t) = align(center)[#text(weight: "bold", t)]
  let abstract-page(t, lang, content) = {
    align(center)[
      #text(weight: "bold", t)
      #v(6pt)
      #for author in authors { [#author#linebreak()] }
      #v(6pt)
      #if lang == "tr" [GAZİ ÜNİVERSİTESİ] else [GAZİ UNIVERSITY]
      #linebreak()
      #subtitle
      #linebreak()
      #if lang == "tr" [Aralık 2026] else [December 2026]
    ]
    v(12pt)
    front-heading(if lang == "tr" { "ÖZET" } else { "ABSTRACT" })
    v(12pt)
    set text(lang: lang, size: 11pt)
    set par(leading: 0.4em, spacing: 0.7em, justify: true)
    content
  }
  abstract-page(upper(title), "en", abstract)
  pagebreak()
  abstract-page("MUTANTPILOT: MAKİNE ÖĞRENMESİ TABANLI PROTEİN MUTASYON ETKİSİ TAHMİNİ VE ADAY ÖNCELİKLENDİRME", "tr", ozet)
  pagebreak()
  {
    set par(leading: 0.4em, spacing: 0.5em)
    front-heading("CONTENTS")
    v(12pt)
    outline(title: none, depth: 3)
  }
  pagebreak()
  {
    set par(leading: 0.4em, spacing: 0.5em)
    front-heading("LIST OF TABLES")
    v(12pt)
    outline(title: none, target: figure.where(kind: table))
  }
  pagebreak()
  {
    set par(leading: 0.4em, spacing: 0.5em)
    front-heading("LIST OF FIGURES")
    v(12pt)
    outline(title: none, target: figure.where(kind: image))
  }
  pagebreak()
  front-heading("SYMBOLS AND ABBREVIATIONS")
  v(12pt)
  grid(columns: (25mm, 1fr), row-gutter: 10pt,
    [*avGFP*], [Green fluorescent protein from _Aequorea victoria_],
    [*cgreGFP*], [Green fluorescent protein from _Clytia gregaria_],
    [*DMS*], [Deep mutational scanning],
    [*ESM-1v*], [Evolutionary Scale Modeling variant effect model],
    [*GFP*], [Green fluorescent protein],
    [*MAE*], [Mean absolute error],
    [*Q1–Q3*], [First to third quartiles],
    [*SD*], [Standard deviation],
    [*SHA-256*], [Secure Hash Algorithm, 256-bit],
  )
  pagebreak(to: "odd")
  counter(page).update(1)
  set page(numbering: "1", header-ascent: 33%, header: context {
    let n = counter(page).get().first()
    align(if calc.odd(n) { right } else { left })[
      #text(10pt, str(n))
    ]
  }, footer: none)

  // First-level sections begin on odd pages, as in the Gazi writing guide.
  show heading.where(level: 1): it => {
    pagebreak(weak: true, to: "odd")
    if it.numbering != none {
      counter(figure.where(kind: table)).update(0)
      counter(figure.where(kind: image)).update(0)
    }
    set text(size: 12pt, weight: "bold")
    block(below: 18pt)[
      #if it.numbering != none { counter(heading).display(it.numbering); h(5pt) }
      #upper(it.body)
    ]
  }
  show heading.where(level: 2): set text(size: 12pt, weight: "bold")
  show heading.where(level: 3): set text(size: 12pt, weight: "bold")
  show heading.where(level: 2): set block(above: 15pt, below: 8pt)
  show heading.where(level: 3): set block(above: 12pt, below: 6pt)

  body
}
