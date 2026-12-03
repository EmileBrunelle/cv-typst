#set document(title: "G")
#set page(width: 10cm, height: 8cm, margin: 1cm, footer: context align(center)[Guide #counter(page).display()])
#set text(size: 10pt)
#set heading(numbering: (..n) => [#emph[Ch] #n.pos().map(str).join(".")])
= One
#lorem(30)

== Stranded title
#pagebreak(weak: true)
#lorem(20)
