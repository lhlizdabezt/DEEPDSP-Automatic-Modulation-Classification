#let preview = sys.inputs.at("view", default: "page") == "figure"
#let ink = rgb("#122f43")
#let teal = rgb("#00685e")
#let red = rgb("#9a4c2e")
#let paper = rgb("#eef4f7")
#let rows = csv("test_predictions.csv", row-type: dictionary)
#let labels = ("BPSK", "QPSK", "8PSK", "16QAM", "2FSK", "4FSK")
#assert(rows.len() == 1320)
#assert(rows.map(r => r.index).dedup().len() == 1320)
#let paired = labels.map(name => {
  let group = rows.filter(r => r.true_label == name)
  assert(group.len() == 220)
  let cnn = group.filter(r => r.cnn_prediction == name).len()
  let hybrid = group.filter(r => r.hybrid_prediction == name).len()
  let gained = group.filter(r => r.cnn_prediction != name and r.hybrid_prediction == name).len()
  let lost = group.filter(r => r.cnn_prediction == name and r.hybrid_prediction != name).len()
  assert(gained - lost == hybrid - cnn)
  (name, cnn, hybrid, gained, lost, hybrid - cnn)
})
#assert(range(1,6).map(n => paired.map(r => r.at(n)).sum()) == (948, 970, 60, 38, 22))
#assert(paired.at(2).slice(3) == (25, 14, 11))
#assert(paired.at(1).slice(3) == (20, 19, 1))
#assert(rows.filter(r => r.true_label == "QPSK" and r.hybrid_prediction == "8PSK").len() == 85)
#assert(rows.filter(r => r.true_label == "8PSK" and r.hybrid_prediction == "QPSK").len() == 49)

#set document(title: "Modulation classification | Paired predictions", author: "Luong Hai Long")
#set page(paper: "a4", margin: if preview { 13pt } else { 20mm }, height: if preview { auto } else { 297mm }, fill: white)
#set text(font: "Libertinus Serif", size: 11.7pt, fill: ink, lang: "en", region: "US")
#set par(leading: .6em, spacing: .85em)
#let label(s) = text(size: 10pt, weight: "bold", fill: teal, tracking: 0.65pt, s)
#let sub(s) = block(above: 17pt, below: 9pt, text(size: 15pt, weight: "bold", s))

#let comparison() = {
  let bar(n, color, right-edge: false) = {
    let w = if preview { 4.4pt } else { 3.8pt }
    let b = box(width: w * n, height: if preview { 9pt } else { 7pt }, fill: color, stroke: none)
    let value = text(fill: color, weight: "bold", str(n))
    if right-edge { [#value #h(2pt) #b] } else { [#b #h(2pt) #value] }
  }
  set text(size: if preview { 14pt } else { 11.5pt })
  table(
    columns: (1fr, auto, auto, auto, auto, auto),
    align: (left, center, center, right, left, center),
    stroke: none,
    inset: (x: 9pt, y: 8pt),
    fill: (x, y) => if y == 0 { ink } else if y == 7 { rgb("#d9f1ea") } else if calc.odd(y) { paper } else { white },
    table.header(..("Class", "CNN", "Hybrid", "Lost", "Gained", "Net").map(s => text(weight: "bold", fill: white, s))),
    ..paired.map(row => (
      row.first(), str(row.at(1)), str(row.at(2)), bar(row.at(4), red, right-edge: true), bar(row.at(3), teal),
      text(weight: "bold", "+" + str(row.last()))
    )).flatten(),
    [*Total*], [*948*], [*970*], [*38*], [*60*], [*+22*]
  )
}

#if preview [
  #text(weight: "bold", size: 20pt)[8PSK accounts for half the net gain in correct predictions]
  #v(2pt)
  #comparison()
  #text(size: 13pt)[Each class has 220 synthetic test frames. Counts show correct predictions and changes from the convolutional neural network (CNN) to the hybrid model.]
] else [
  #label("DIGITAL SIGNAL PROCESSING    /    DEEPDSP-AMC") #h(1fr) #label("MODEL EVALUATION")
  #line(length: 100%, stroke: 0.7pt + teal)
  #text(size: 24pt, weight: "bold")[Which modulation classes improved?]

  Adding a random forest to a convolutional neural network (CNN) raised the number of correct predictions from 948 to 970 on the same 1,320 synthetic test frames. Half of the net gain came from 8PSK. For QPSK, the models differed by just one correct prediction.

  #sub("Comparing decisions on the same frames")
  #comparison()
  #text(size: 10.6pt)[*Table 1.* Each class has 220 test frames. CNN and Hybrid count correct predictions. A loss means only the CNN was correct. A gain means only the hybrid was correct. Net change equals gains minus losses.]

  The hybrid corrected 60 errors and introduced 38. Both classifiers were correct on 910 frames and wrong on 312. Calculating from the counts gives an increase of $100 times (970 - 948) / 1320 approx 1.67$ percentage points.

  #sub("Where the model still struggles")
  The hybrid labeled 85 of 220 QPSK frames as 8PSK. In the other direction, it labeled 49 of 220 8PSK frames as QPSK. These two errors accounted for 134 of the hybrid’s 350 mistakes. QPSK and 8PSK had the lowest recall on this split.

  #sub("How to check the result")
  The Python replay regenerates 6,600 frames across 11 signal-to-noise ratios from −12 to 18~dB. It fits the 400-tree forest on 4,488 training frames and loads the saved CNN weights. On 792 validation frames, the best macro F1 score among 21 candidate mixtures gave a CNN weight of 0.55.

  The replay matched the frame ID, label, signal-to-noise ratio, and all three model decisions on every held-out frame. These results apply to a single simulation. Performance on radio recordings remains untested.

  #v(1fr)
  #line(length: 100%, stroke: 0.55pt + teal)
  #let base = "https://github.com/lhlizdabezt/DEEPDSP-Automatic-Modulation-Classification/blob/v1.0.3/"
  #text(size: 10pt)[Luong Hai Long  /  Model comparison #h(1fr) #link(base + "results/test_predictions.csv")[#underline[Predictions]] #h(10pt) #link(base + "qa/replay_inference.py")[#underline[Replay script]]]
]
