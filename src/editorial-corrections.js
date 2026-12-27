// Reviewed public-profile corrections, 29 October 2026.
// Keep original routes and original publication text. These overrides survive a WordPress reimport.
const dates = {
  "ird-crackdown-overseas-student-loan-debt-davetaxnz": "2025-09-10",
  "dave-ananth-student-loan-enforcement-newstalk": "2025-07-04",
  "davetaxnz-student-loan-repayment-challenges": "2026-03-09",
  "tax-debt-enforcement-timing": "2026-02-17",
  "malaysia-needs-gst-again": "2026-08-17",
};
export function applyProfileAuditCorrections(article) {
  const originalDate = dates[article.slug];
  if (originalDate) article = { ...article, archivedDate: article.isoDate, isoDate: originalDate,
    date: new Intl.DateTimeFormat("en-NZ", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(originalDate + "T00:00:00Z")),
    dateLabel: "Originally published" };
  if (article.slug === "nz-crypto-tax-disposals") article = { ...article,
    title: "NZ Crypto Tax Disposals: Why Trades and Swaps Can Trigger Tax",
    summary: "Crypto trades and swaps can create taxable disposals even when no money is withdrawn. Dave Ananth explains why transaction records and the circumstances of acquisition matter.",
    contentHtml: '<p><strong>Tax treatment:</strong> A disposal does not necessarily mean tax is payable. The applicable rules and individual facts matter. Where gains are taxable, acquisition costs, transaction fees and allowable losses must also be considered. Transfers between wallets you own are not disposals. See <a href="https://www.ird.govt.nz/cryptoassets/individual/buying-selling" target="_blank" rel="noopener noreferrer">Inland Revenue’s cryptoasset guidance</a>. The original published analysis follows.</p>' + article.contentHtml };
  if (article.slug === "ird-tax-debt-negotiation-beats-liquidation") article = { ...article,
    title: "IRD Tax Debt Negotiation: When It May Be an Alternative to Liquidation",
    summary: "For a viable business, a credible tax-debt proposal may offer an alternative to liquidation. The available options depend on the evidence, current compliance and Inland Revenue’s decisions." };
  if (article.slug === "malaysia-needs-gst-again") article = { ...article,
    title: "Malaysia needs GST again",
    author: "Dave Ananth" };
  return applyBorrowerCorrections(article);
}

// Source-linked corrections for archived student-loan guidance.

const loanLaw = "https://www.legislation.govt.nz/act/public/2011/62/en/latest/sections/DLM5991316/";
const atoArrangement = "https://www.ird.govt.nz/about-us/information-sharing/international-agreements/ato";
const travelChecklist = "/articles-media/returning-new-zealand-old-student-loan-five-things/";
const warrantExplanation = '<p>Overdue repayments alone do not trigger arrest. Under <a href="' + loanLaw + '">sections 162A and 162B of the Student Loan Scheme Act 2011</a>, Inland Revenue must first notify an overseas-based borrower of the default. The offence concerns knowingly failing or refusing, by the date in the notice, to make reasonable efforts to pay or to arrange payment. Inland Revenue can apply for a warrant. A District Court judge, or a registrar in an urgent case when a judge is unavailable, decides whether to issue it and must be satisfied that the offence was committed and that the person is about to leave or attempt to leave New Zealand.</p>';
const travelAdvice = '<p>If you are planning a trip, check your loan status and any Inland Revenue notices early. If you engage me, I can assess your situation and talk to Inland Revenue about repayment or hardship options. No one can guarantee what will happen at the border or how long a decision will take. See my <a href="' + travelChecklist + '">checklist for travelling to New Zealand</a> or <a href="/#contact">contact me about your situation</a>.</p>';

const borrowerCorrections = new Map([
  ["i-live-in-australia-and-my-nz-student-loan-has-doubled-what-can-i-do", [
    [/<li><strong>Working with the Australian Tax Office \(ATO\)<\/strong> to identify your income and location<\/li>/, '<li><strong>Getting updated contact details from the Australian Taxation Office (ATO).</strong> The published <a href="' + atoArrangement + '">student-loan arrangement</a> lists contact and identity details, not income.</li>'],
    [/<li><strong>Issuing arrest warrants<\/strong> to prevent you from leaving New Zealand if you return<\/li>/, '<li><strong>Applying to the District Court for an arrest warrant</strong> if the legal conditions are met</li>'],
    [/<p>The arrest warrant issue is the one that shocks people most\.[^<]*<\/p>/, warrantExplanation],
    [/<li><strong>Fast resolution<\/strong>[^<]*<\/li>/, '<li><strong>Timing depends on the case</strong> and on Inland Revenue’s response.</li>'],
    [/<p>An arrest warrant is only applied for when IRD believes[^<]*<\/p>/, travelAdvice],
    [/<li><strong>Website: davetaxnz\.nz\/book-a-consultation<\/strong><\/li>/, '<li><strong><a href="/#contact">Contact Dave</a></strong></li>'],
  ]],
  ["can-ird-arrest-me-at-the-border-over-my-student-loan", [
    [/<h2>Yes, IRD Can Arrest You[^<]*<\/h2>/, '<h2>Inland Revenue can apply for a warrant</h2>'],
    [/<p>Under New Zealand law, Inland Revenue can apply[^<]*<\/p>/, warrantExplanation],
    [/<p>However, the Government has significantly increased enforcement funding[^<]*<\/p>/, '<p>Inland Revenue describes these arrests as a last resort. Enforcement funding alone does not tell us how often arrests are made.</p>'],
    [/<h2>When Is a Student Loan Border Arrest Actually Likely\?<\/h2>\s*<p>Based on my experience[\s\S]*?<\/ul>/, '<h2>What to check before flying</h2><p>Start with your loan statement and any default notice. Check the date in the notice, what steps you took to pay or arrange payment, and whether Inland Revenue has confirmed any arrangement in writing. A large balance is not, by itself, grounds for a warrant.</p>'],
    [/<p>I regularly act for overseas borrowers in exactly this situation\.[\s\S]*?In most cases, this can be resolved within days\.<\/p>/, travelAdvice],
    [/<p>If IRD has already sent you warning letters or emails[^<]*<\/p>/, '<p>If Inland Revenue has sent you a warning or default notice, check the deadline and act on it. If you seek advice, keep a copy of the notice and your replies.</p>'],
    [/<p>I offer a free, no-obligation consultation for overseas borrowers\.[^<]*<\/p>/, '<p>I offer a free initial call for overseas borrowers. We can discuss what you know so far and what to check next. You do not have to be in New Zealand to start that conversation.</p>'],
    [/<li><strong>Website: (?:<a href="\/book-a-consultation\/">)?davetaxnz\.nz\/book-a-consultation(?:<\/a>)?<\/strong><\/li>/, '<li><strong><a href="/#contact">Contact Dave</a></strong></li>'],
  ]],
  ["student-loan-border-arrest", [
    [/<p>A NZ student loan border arrest at Wellington Airport has sent[^<]*<\/p>/, '<p>The arrest at Wellington Airport shows how an overseas student-loan default can become a travel issue. One case does not tell us how often this happens.</p>'],
    [/<p>If a borrower has consistently refused to communicate[^<]*<\/p>/, warrantExplanation],
    [/<h3>Legal Options to Prevent an NZ Student Loan Border Arrest<\/h3>/, '<h3>What you can do before travelling</h3>'],
    [/<p>For expatriates living in Australia, the UK, or further afield,[^<]*<\/p>/, travelAdvice],
  ]],
  ["overseas-student-loan-default-deal", [
    [/<p>The Wellington Airport interception was not an isolated anomaly\.[^<]*<\/p>/, warrantExplanation],
    [/<p>Once an arrest warrant is executed[^<]*<\/p>/, '<p>After an arrest, the borrower is brought before the District Court. The court decides whether the borrower can be released and on what terms. A payment proposal is not an automatic right to depart.</p>'],
    [/<li><strong>Establish a Binding Agreement:<\/strong>[^<]*<\/li>/, '<li><strong>Ask for written confirmation:</strong> If Inland Revenue agrees to a repayment plan or settlement, ask for the terms in writing. Do not assume an arrangement resolves a warrant or guarantees any border outcome. See the <a href="' + travelChecklist + '">travel checklist</a> or <a href="/#contact">contact Dave</a> to discuss your situation.</li>'],
  ]],
]);

function applyBorrowerCorrections(article) {
  const edits = borrowerCorrections.get(article.slug);
  if (!edits) return article;
  let contentHtml = article.contentHtml;
  for (const [pattern, replacement] of edits) {
    contentHtml = contentHtml.replace(pattern, () => replacement);
  }
  if (article.slug === "student-loan-border-arrest") return {
    ...article,
    summary: "A doctor was arrested over a $180,000 student loan. Here is how the warrant process works and what overseas borrowers can check before travelling.",
    contentHtml,
  };
  return { ...article, contentHtml };
}
