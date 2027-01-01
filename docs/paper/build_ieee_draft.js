const fs = require('fs');
const d = require('docx');
const { Document, Packer, Paragraph, TextRun, AlignmentType, Table, TableRow, TableCell, WidthType,
  BorderStyle, SectionType, Footer, PageNumber } = d;

const F = 'Times New Roman';
const pt = n => n * 2;
const run = (t, o = {}) => new TextRun({ text: t, font: F, size: pt(o.size || 10), bold: o.b, italics: o.i, smallCaps: o.sc, superScript: o.sup });

// inline markup: **bold**, *italic*
function runs(text, size = 10) {
  const out = []; const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g; let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(run(text.slice(last, m.index), { size }));
    const s = m[0];
    if (s.startsWith('**')) out.push(run(s.slice(2, -2), { size, b: true }));
    else out.push(run(s.slice(1, -1), { size, i: true }));
    last = m.index + s.length;
  }
  if (last < text.length) out.push(run(text.slice(last), { size }));
  return out;
}
const P = (text, o = {}) => new Paragraph({ children: runs(text, o.size || 10), alignment: o.align || AlignmentType.JUSTIFIED,
  indent: o.noIndent ? undefined : { firstLine: 202 }, spacing: { after: o.after ?? 0, before: o.before ?? 0, line: 228 } });
const H1 = t => new Paragraph({ children: [run(t, { sc: true })], alignment: AlignmentType.CENTER, keepNext: true,
  spacing: { before: 160, after: 80 } });
const H2 = t => new Paragraph({ children: [run(t, { i: true })], keepNext: true, spacing: { before: 80, after: 40 } });
const B = t => new Paragraph({ children: runs(t, 10), alignment: AlignmentType.JUSTIFIED, indent: { left: 202, hanging: 142 }, spacing: { line: 228 } });

const COLW = 5040; // one column in DXA (3.5 in)
const thin = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function table(label, captext, header, rows, widths, note) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, w, o = {}) => new TableCell({ width: { size: w, type: WidthType.DXA },
    margins: { top: 20, bottom: 20, left: 50, right: 50 },
    borders: { top: o.top ? thin : none, bottom: o.bottom ? thin : none, left: none, right: none },
    children: [new Paragraph({ alignment: o.left ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runs(t, 7.5).map(r => r) })] });
  const trs = [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(`**${h}**`, widths[i], { top: true, bottom: true, left: i === 0 })) })];
  rows.forEach((r, ri) => trs.push(new TableRow({ children: r.map((c, i) => cell(c, widths[i], { left: i === 0, bottom: ri === rows.length - 1 })) })));
  const out = [
    new Paragraph({ children: [run(label, { size: 8, sc: true })], alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120 } }),
    new Paragraph({ children: [run(captext, { size: 8, sc: true })], alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 40 } }),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: trs }),
  ];
  if (note) out.push(new Paragraph({ children: runs(note, 7.5), alignment: AlignmentType.JUSTIFIED, spacing: { before: 30, after: 120 } }));
  else out.push(new Paragraph({ children: [], spacing: { after: 80 } }));
  return out;
}

// ---------- content ----------
const title = 'LexFlow: Grounded Hybrid Clause Extraction and Risk Flagging for Indian Legal Contracts';
const authors = [
  ['Mayank Sharma', 'Pranshu Kaushik'],
];
const abstract = 'Clause extraction models are mostly trained on US contracts, such as the lawyer-labelled CUAD dataset, and it has not been measured how well such an extractor finds clauses in Indian agreements, which rely on Indian courts, arbitration seats, stamp duty and security deposits. We build InContract v0.1, a corpus of 27 public Indian agreements (186,093 words, 5,884 clauses) annotated at clause level with 20 clause types: 14 from CUAD and 6 India-specific. Every contract was annotated in two independent annotation exercises; inter-annotator agreement is Cohen\u2019s kappa 0.96 (95% CI 0.95\u20130.97), and the 58 disagreements were adjudicated. A CUAD-trained classifier, used without any tuning on Indian data, finds 76% (70\u201381) of contract-level clause occurrences on InContract against 85% (82\u201387) on CUAD\u2019s test contracts, a drop of 9 points (3\u201315). The drop is concentrated in Exclusivity, Insurance and Cap On Liability; inspection of the missed clauses suggests Indian drafting that expresses exclusivity as restrictions and limits liability through exemptions rather than caps. These results form the first stage of LexFlow, a system for grounded hybrid clause extraction and risk flagging; its extraction and risk-flagging results will be added in later versions.';
const keywords = 'legal NLP, contract review, clause extraction, domain transfer, Indian contracts, CUAD, inter-annotator agreement';

const body = [];
const push = (...x) => body.push(...x.flat());

push(H1('I. Introduction'));
push(P('Reviewing a contract means finding its clauses: when it starts and ends, how it can be terminated, who bears liability, how disputes are resolved. Automated clause extraction can make that first pass faster and more consistent, and it is especially valuable where legal help is costly, as it is for many small businesses and tenants in India.'));
push(P('The public resources for this task are almost entirely American. CUAD [1], the standard benchmark for contract review, contains 510 US contracts labelled by lawyers with 41 clause types, and most clause datasets are drawn from US SEC filings [2], [3]. Indian agreements share the common-law tradition but differ in what they contain and how they say it: leave-and-licence agreements instead of leases, security deposits, lock-in periods, stamp duty and registration, and dispute clauses that name an arbitration seat in India. Whether an extractor trained on US contracts still works on Indian ones has, to our knowledge, not been measured on whole, annotated Indian agreements.'));
push(P('LexFlow, the system this work belongs to, combines a language model with a trained classifier, checks every extracted clause against the contract text, and flags risky clauses. This draft reports its first stage, the data and the transfer study; results for the full system will be added in later versions. Our contributions are: (1) InContract v0.1, a corpus of 27 public Indian agreements of eleven kinds, annotated with 14 CUAD clause types and 6 India-specific ones under a written guide; (2) two independent annotation exercises over every contract, with inter-annotator agreement measured by Cohen\u2019s kappa [12] and every disagreement adjudicated; (3) a transfer study of a CUAD-trained clause classifier on InContract, with bootstrap confidence intervals over contracts; and (4) a failure analysis of the clause types that transfer worst.'));

push(H1('II. Related Work'));
push(H2('A. Contract datasets'));
push(P('CUAD [1] provides 510 US commercial contracts with 41 clause types marked by lawyers and is the basis of our classifier and of 14 of our clause types. LEDGAR [2] and the contract tasks of LexGLUE [3] classify provisions from SEC filings. ACORD [4] adds expert-annotated clause retrieval for drafting. All are drawn from US agreements.'));
push(H2('B. Indian legal NLP'));
push(P('InLegalBERT [5] pre-trains BERT on Indian court judgments. ICAT [6] collects contract clauses quoted in Indian judgments. LAUKIN [7] pairs clauses from Australian, UK and Indian contracts and labels whether they are legally equivalent, showing that drafting differs across these common-law jurisdictions. None of these annotates clause types across whole Indian agreements.'));
push(H2('C. Closest work'));
push(P('A publicly released Indian contract clause classifier [8] trains on LEDGAR and tests on 195 clauses from Indian government contract templates, with labels taken from clause headings (about 5% estimated label noise). It reports macro-F1 of 0.64\u20130.68 when trained on US data only and 0.78\u20130.81 with Indian clauses added. Our study differs in task and data: we evaluate CUAD\u2019s extraction task over whole contracts rather than classification of pre-cut clauses, our labels are clause-level annotations with measured agreement and adjudication, and our corpus spans eleven kinds of agreement and six India-specific clause types.'));
push(H2('D. Language models on contracts'));
push(P('Recent work analyses rental contract clauses with large language models [9], which our wider project builds on, and benchmarks language models on clause-level risk [10], contract discrepancies [11] and multi-clause compliance reasoning [13]. These evaluate reasoning on US or synthetic material; we measure transfer to Indian agreements.'));

push(H1('III. The InContract v0.1 Corpus'));
push(H2('A. Sources and selection'));
push(P('We used public documents only: exhibits filed by Indian companies on SEC EDGAR (23 contracts), a lender\u2019s published agreement format (1), and general conditions of contract published by Indian government bodies on their own websites (3). A contract was kept only if a clause chooses Indian law to govern it; agreements under foreign law, or with Indian law only for arbitration, were excluded. Forty contracts were collected; the 27 that had passed anonymisation checks by 26 December 2026 form v0.1. They comprise leave-and-licence agreements (5), leases (4), services (4), debenture subscriptions (3), government conditions of contract (3), supply (2), joint ventures (2), and one each of employment, loan, software licence and shareholders\u2019 agreement; 20 are signed and 7 are standard formats. Together they contain 186,093 words (anonymised texts split on white space) and 5,884 clauses.'));
push(H2('B. Anonymisation'));
push(P('Although the sources are public, personal data was removed before annotation: names of individuals, signatures, addresses and premises locations, phone numbers, e-mail addresses, identity numbers, bank details and individual amounts were replaced with placeholders, while company and lender names were kept. A script made the first pass; one author then checked every contract and the other passed it, and each check is logged per contract.'));
push(H2('C. Annotation guide'));
push(P('The guide defines 20 clause types. Fourteen are CUAD types with CUAD\u2019s own definitions (Table III lists them). Six are India-specific and defined by the authors: *lock-in period*, *security deposit and refund*, *notice period*, *stamp duty and registration*, *arbitration seat and jurisdiction* and *Indian governing law*. Clarifications were added as questions arose (versions 1.0\u20131.2); for example, dates that appear only in a title or header are not Effective Date, and a clause excluding categories of damages counts as Cap On Liability. Each contract is split into clauses (roughly sentences), and a clause may carry several types.'));

push(H1('IV. Annotation and Agreement'));
push(H2('A. Procedure'));
push(P('Every contract was annotated in two independent annotation exercises, Annotator 1 and Annotator 2, each working only from the guide and the contract under one fixed set of instructions derived from the guide, one contract at a time and without access to the other\u2019s labels. Long contracts were annotated in batches of up to 80 clauses, each with the full contract as context. Every output was validated against the clause list and label set, and both datasets were frozen with a manifest of file hashes before agreement was computed. [Annotator description and AI-use statement to be completed before submission, as publisher policy requires.]'));
push(H2('B. Agreement'));
push(P('We compute Cohen\u2019s kappa [12] on two units: clause \u00d7 type (5,884 clauses \u00d7 20 types = 117,680 decisions), our main unit, and contract \u00d7 type (540 decisions). Confidence intervals come from 2,000 bootstrap resamples of contracts (seed 2027). Table I shows high agreement on both units; the lowest per-type values are Renewal Term and Cap On Liability (0.88) and Change Of Control (0.89).'));
push(table('Table I', 'Inter-annotator agreement (27 contracts)',
  ['Unit', 'Decisions', 'Pooled \u03ba [95% CI]', 'Mean \u03ba (types)'],
  [['Clause \u00d7 type', '117,680', '0.96 [0.95, 0.97]', '0.95 (20)'],
   ['Contract \u00d7 type', '540', '0.98 [0.96, 0.99]', '0.97 (18)']],
  [1500, 1060, 1380, 1100]));
push(H2('C. Adjudication'));
push(P('The two annotators disagreed on 58 clause-type decisions in 57 clauses. The authors decided each one against the guide (28 yes, 30 no). Three Cap On Liability decisions were revised, after the failure analysis of Section VI, to make damage-category exclusions consistent with how both annotators had labelled such clauses elsewhere; the effect is reported in Section VI-C. Clauses that an annotator marked ambiguous but on which both agreed (339) were not adjudicated. The adjudicated labels keep every answer the two annotators shared; measured against them, Annotator 1 reaches F1 0.98 (precision 0.98, recall 0.99) and Annotator 2 F1 0.98 (0.98, 0.98). Because shared answers were not reviewed further, these scores are upper bounds.'));

push(H1('V. Transfer Study'));
push(H2('A. Classifier'));
push(P('The extractor is a TF-IDF representation (word unigrams and bigrams) with one logistic regression per clause type, trained on CUAD\u2019s 408 training contracts. For each type, a decision threshold and the number of passages reported per contract were tuned on a validation split of the training contracts. On CUAD\u2019s 102 test contracts it finds 538 of 636 labelled clause occurrences (recall 0.846). Training took 170 s and an estimated 0.00056 kWh (CodeCarbon). The model and its thresholds were applied to InContract unchanged.'));
push(H2('B. Evaluation'));
push(P('We evaluate the 14 shared types at the contract \u00d7 type level used in our CUAD evaluation: a type counts as found in a contract when a reported passage overlaps a clause labelled with that type by at least half of the shorter of the two. Precision counts a reported type as correct when it is found by this rule. The six India-specific types do not exist in CUAD and are only counted. Intervals are 95% percentile bootstrap intervals over contracts (2,000 resamples, seed 2027), and the difference to CUAD resamples both sets independently.'));
push(H2('C. Results'));
push(P('Pooled over the shared types, recall falls from 85% on CUAD to 76% on InContract, a drop of 9 points whose interval excludes zero (Table II). Precision does not fall, so the classifier mainly misses Indian clauses rather than inventing them. Table III breaks recall down by type. Exclusivity, Insurance and Cap On Liability fall most, and Expiration Date also falls; Governing Law is found in every contract. Several types rest on few contracts, so their intervals are wide.'));
push(table('Table II', 'CUAD-trained classifier, 14 shared types',
  ['Metric', 'InContract (27)', 'CUAD test (102)', 'Difference'],
  [['Recall', '76% [70, 81]', '85% [82, 87]', '\u22129 [\u221215, \u22123]'],
   ['Precision', '79% [74, 85]', '75% [72, 78]', '\u2014'],
   ['F1', '77% [73, 82]', '80% [77, 82]', '\u2014']],
  [1100, 1360, 1360, 1220],
  'InContract recall: 143 of 189 contract-type pairs; CUAD: 538 of 636. Brackets: 95% bootstrap intervals over contracts.'));
push(table('Table III', 'Recall per shared type (n = contracts with the type)',
  ['Clause type', 'n', 'InContract', 'CUAD test', 'Diff.'],
  [['Effective Date', '25', '80 [64, 96]', '64 [53, 75]', '+16'],
   ['Expiration Date', '19', '68 [46, 89]', '91 [84, 97]', '\u221223'],
   ['Renewal Term', '8', '88 [60, 100]', '96 [87, 100]', '\u22129'],
   ['Governing Law', '27', '100 [100, 100]', '96 [92, 100]', '+4'],
   ['Termination For Convenience', '14', '64 [38, 88]', '86 [73, 97]', '\u221222'],
   ['Anti-Assignment', '22', '86 [70, 100]', '92 [84, 97]', '\u22125'],
   ['Exclusivity', '6', '17 [0, 51]', '79 [63, 92]', '\u221262*'],
   ['Non-Compete', '6', '83 [50, 100]', '70 [50, 89]', '+14'],
   ['Cap On Liability', '14', '71 [45, 93]', '95 [89, 100]', '\u221224*'],
   ['Insurance', '11', '45 [12, 78]', '81 [67, 94]', '\u221236*'],
   ['Audit Rights', '18', '72 [50, 92]', '87 [75, 97]', '\u221215'],
   ['License Grant', '10', '70 [40, 100]', '82 [71, 92]', '\u221212'],
   ['Change Of Control', '7', '86 [56, 100]', '81 [65, 95]', '+5'],
   ['Minimum Commitment', '2', '50 [0, 100]', '66 [48, 81]', '\u221216']],
  [1640, 300, 1080, 1080, 600],
  'Recall in %. * difference interval excludes zero (Expiration Date is not marked because its interval\u2019s upper bound rounds to 0). Governing Law\u2019s interval has zero width because all 27 were found. India-specific types, counted only: arbitration seat and jurisdiction 26 contracts, Indian governing law 27, notice period 15, security deposit 14, stamp duty and registration 14, lock-in period 10.'));

push(H1('VI. Analysis'));
push(H2('A. Why clauses are missed'));
push(P('For the three weakest types we compared, per contract, the classifier\u2019s best score with the type\u2019s threshold and read the missed clauses. *Exclusivity* was found in 1 of 6 contracts. Indian agreements tend to express exclusivity as restrictions without the word \u201cexclusive\u201d: a consultant \u201cshall not hold any other executive, managerial or directorial positions\u201d, a supplier \u201cwill not supply Product to any Third Party\u201d. Scores on these clauses were mostly far below the threshold of 0.8.'));
push(P('*Insurance* was found in 5 of 11 contracts. Three lease insurance clauses scored 0.86\u20130.89, just below the threshold of 0.9, and in one government contract the single passage the classifier may report for this type went to a list item, \u201cInsurance certificate\u201d, rather than the insurance clause. *Cap On Liability* was found in 10 of 14 contracts. US-style exclusions of indirect and consequential damages are found with near-certain scores, but Indian leases limit liability through broad exemptions (the lessor \u201cshall not be liable to the Lessee for any loss\u201d), caps on liquidated damages and caps on a guarantor\u2019s liability, which score low.'));
push(H2('B. What the misses suggest'));
push(P('The misses point to drafting style more than to unfamiliar subject matter: the same legal effect is expressed with different words, and a bag-of-words model trained on US phrasing does not recognise it. Thresholds tuned on CUAD also cost recall where scores sit just below them. Both suggest that a small amount of Indian training data, or a model that reads meaning rather than words, should recover much of the drop; we test this in future work.'));
push(H2('C. Effect of the adjudication revision'));
push(P('Because three Cap On Liability decisions were revised after the failure analysis, we report the transfer study on the 23 contracts annotated first under both sets of decisions. Only Cap On Liability changes: its recall rises from 55% to 67%, and pooled recall moves from 74% to 75%. The pooled conclusion does not depend on the revision.'));

push(H1('VII. Limitations'));
push(P('The corpus is small: 27 contracts, and several types occur in only 2\u20137 of them, so per-type intervals are wide. The reference labels keep every answer both annotators shared without further review, so an error made by both is not corrected; annotator scores against it are upper bounds, and the transfer figures carry the same uncertainty in both directions. Ambiguous clauses on which the annotators agreed were not adjudicated. The agreements are public and mostly filed on SEC EDGAR, so they may not represent everyday Indian contracts. Finally, we evaluate one classifier; other models may transfer differently.'));

push(H1('VIII. Conclusion'));
push(P('We built InContract v0.1, a clause-annotated corpus of 27 public Indian agreements with six India-specific clause types and high inter-annotator agreement, and measured how a CUAD-trained clause classifier transfers to it. Recall falls by 9 points overall and much more for Exclusivity, Insurance and Cap On Liability, where Indian agreements express the same effect in different words. Next, we will grow the corpus to more than 150 contracts, retrain and compare models on Indian data, and evaluate LexFlow\u2019s combination of a language model and the classifier, in which every extracted clause is checked against the contract text, together with its risk flagging.'));

const refs = [
  'D. Hendrycks, C. Burns, A. Chen and S. Ball, \u201cCUAD: An expert-annotated NLP dataset for legal contract review,\u201d in *Proc. NeurIPS Datasets and Benchmarks Track*, 2021. arXiv:2103.06268.',
  'D. Tuggener, P. von D\u00e4niken, T. Peetz and M. Cieliebak, \u201cLEDGAR: A large-scale multi-label corpus for text classification of legal provisions in contracts,\u201d in *Proc. 12th Language Resources and Evaluation Conf. (LREC)*, Marseille, France, 2020, pp. 1235\u20131241.',
  'I. Chalkidis et al., \u201cLexGLUE: A benchmark dataset for legal language understanding in English,\u201d in *Proc. 60th Annu. Meeting of the ACL*, 2022.',
  'S. H. Wang, M. Zubkov, K. Fan, S. Harrell, Y. Sun, W. Chen, A. Plesner and R. Wattenhofer, \u201cACORD: An expert-annotated retrieval dataset for legal contract drafting,\u201d in *Proc. 63rd Annu. Meeting of the ACL (Vol. 1: Long Papers)*, Vienna, Austria, 2025, pp. 24739\u201324762, doi:10.18653/v1/2025.acl-long.1206.',
  'S. Paul, A. Mandal, P. Goyal and S. Ghosh, \u201cPre-trained language models for the legal domain: A case study on Indian law,\u201d in *Proc. ICAIL*, 2023. arXiv:2209.06049.',
  'Schematise, \u201cIndian Contracts in Adjudicated Texts (ICAT), version 1,\u201d Hugging Face dataset schematise/ICAT-version1, CC BY-SA 4.0.',
  'A. Singh, A. Joshi, J. Jiang, H.-Y. Paik and M. F. Cheong, \u201cLAUKIN: A multi-jurisdictional common law contract dataset,\u201d arXiv:2606.13184, Jun. 2026.',
  'Moinaknaskar (Hugging Face user), \u201cIndian contract clause classifier (InLegalBERT),\u201d Hugging Face model Moinaknaskar/indian-contract-clause-classifier, MIT licence, undated. Accessed: Dec. 27, 2026.',
  'V. Carneiro-Diaz, A. Grille-Zallas and D. Lage-Etchart, \u201cAutomated legal analysis of rental contract clauses using large language models,\u201d *SoftwareX*, vol. 31, Art. no. 102337, 2025, doi:10.1016/j.softx.2025.102337.',
  'S. Liu, Z. Li, R. Ma, H. Zhao and M. Du, \u201cContractEval: Benchmarking LLMs for clause-level legal risk identification in commercial contracts,\u201d arXiv:2508.03080, 2025.',
  'M. Roy Choudhury, A. Chandramouli, M. Anand and V. Gupta, \u201cBetter call CLAUSE: A discrepancy benchmark for auditing LLMs legal reasoning capabilities,\u201d arXiv:2511.00340, 2025.',
  'J. Cohen, \u201cA coefficient of agreement for nominal scales,\u201d *Educ. Psychol. Meas.*, vol. 20, no. 1, pp. 37\u201346, 1960.',
  'A. Singh, D. Aggarwal, P. Bhagat, A. Khan, S. Malik and A. P. Azad, \u201cCOMPACT: Building compliance paralegals via clause graph reasoning over contracts,\u201d in *Proc. 19th Conf. European Chapter of the ACL (EACL), Vol. 1: Long Papers*, Rabat, Morocco, 2026, pp. 8081\u20138112.',
];
push(H1('References'));
refs.forEach((r, i) => body.push(new Paragraph({ children: [run(`[${i + 1}]\t`, { size: 8 }), ...runs(r, 8)], alignment: AlignmentType.JUSTIFIED,
  tabStops: [{ type: 'left', position: 360 }], indent: { left: 360, hanging: 360 }, spacing: { after: 30, line: 200 } })));

// ---------- front matter ----------
const front = [
  new Paragraph({ children: [run(title, { size: 22 })], alignment: AlignmentType.CENTER, spacing: { after: 200 } }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Mayank Sharma and Pranshu Kaushik', { size: 11 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [run('SRM Institute of Science and Technology, Kattankulathur, Chennai, India', { size: 10, i: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Guide: Dr. V. S. Saranya', { size: 10 })], spacing: { after: 80 } }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Draft v0.3 for Review I, 1 January 2027. Every number is taken from a recorded run in the project repository.', { size: 8, i: true })], spacing: { after: 200 } }),
];
const abstractP = [
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 220 }, children: [run('Abstract\u2014', { size: 9, b: true, i: true }), run(abstract, { size: 9, b: true })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120, line: 220 }, children: [run('Index Terms\u2014', { size: 9, b: true, i: true }), run(keywords, { size: 9, b: true })] }),
];

const page = { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1440, left: 900, right: 900 } };
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: F, size: 16 })] })] });
const doc = new Document({
  styles: { default: { document: { run: { font: F, size: 20 } } } },
  sections: [
    { properties: { page }, footers: { default: footer }, children: front },
    { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 360, equalWidth: true } }, footers: { default: footer }, children: [...abstractP, ...body] },
  ],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync('LexFlow_IEEE_Draft_v0.3.docx', b); console.log('ok', b.length); });
