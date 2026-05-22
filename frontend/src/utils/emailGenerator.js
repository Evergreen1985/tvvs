// ── What each org type is typically trying to solve ──────────────────────────
const ORG_PAIN = {
  'Government Agency':        'manual vehicle verification bottlenecks, cross-border compliance gaps, and fraud detection at scale',
  'Government Ministry':      'fragmented vehicle registry systems, slow document validation, and lack of real-time compliance visibility',
  'Government Authority':     'outdated ANPR infrastructure, manual plate cross-referencing, and inability to flag stolen or sanctioned vehicles instantly',
  'Federal Authority':        'multi-jurisdiction vehicle data inconsistency, slow inter-agency data sharing, and high manual review costs',
  'State Government':         'state-level registry integration gaps, expired registration enforcement, and insurance compliance tracking',
  'Transport Authority':      'high-volume ANPR validation with low auto-approval rates, congestion zone enforcement, and real-time fleet classification',
  'Government Customs':       'cross-border vehicle fraud, document forgery detection, and slow customs clearance for commercial vehicles',
  'Government Revenue':       'vehicle tax evasion, registration mismatches, and manual audit trails across millions of records',
  'Government Smart City':    'siloed transport data, inability to validate vehicles in real time across smart infrastructure, and poor analytics visibility',
  'Law Enforcement':          'stolen vehicle detection latency, INTERPOL/sanctions cross-referencing delays, and mobile ANPR accuracy gaps',
  'Supranational Government': 'cross-member-state vehicle compliance harmonization, fragmented national registry access, and audit trail standardization',
  'Logistics Enterprise':     'fleet compliance costs across multiple jurisdictions, manual plate verification delays, and lack of real-time exception alerts',
  'Shipping Enterprise':      'port vehicle validation inefficiencies, cross-country compliance tracking, and manual documentation for large fleets',
  'Infrastructure Operator':  'ANPR backend accuracy limitations, high false-positive rates, and inability to validate vehicles against live registry data',
  'Toll Operator':            'manual validation fallback at gantries, inability to flag fraudulent plates in real time, and high dispute resolution costs',
  'Port Authority':           'truck and commercial vehicle validation throughput bottlenecks, document forgery detection, and port security compliance',
  'Technology Vendor (Partner)': 'gap in AI vehicle validation engine for existing platform, dependency on manual lookups, and customer demand for real-time compliance',
  'FinTech/FASTag':           'FASTag fraud detection, vehicle-to-registration mismatch at toll lanes, and real-time validation at scale',
  'Municipal Government':     'city fleet compliance tracking, parking enforcement accuracy, and integration with smart city transport data',
  'Public Transport':         'fleet registration compliance, manual inspection scheduling inefficiencies, and absence of AI-assisted vehicle classification',
}

// ── Country-specific registry/program context ─────────────────────────────
const COUNTRY_CONTEXT = {
  'United States':   'integrating with SAM.gov tender requirements and CBP/FMCSA compliance frameworks',
  'United Kingdom':  'aligning with DVLA ANPR standards and Contracts Finder procurement requirements',
  'Germany':         'meeting BALM/TÜV inspection integration standards and EU GDPR data handling requirements',
  'India':           'integrating with VAHAN 4.0, FASTag, and MoRTH digitization mandates across state RTOs',
  'UAE':             'aligning with RTA smart mobility roadmap and UAE National AI Strategy 2031 objectives',
  'Sweden':          'supporting Schengen border AI program and Nordic joint procurement frameworks',
  'France':          'connecting with EUCARIS and DGDDI customs modernization requirements',
  'Kuwait':          'enabling GCC cross-border vehicle compliance and fleet digitization across Gulf logistics corridors',
  'Belgium (EU)':    'supporting EU Digital Customs Strategy 2026 across all 27 member states',
  'Singapore':       'integrating with PSA smart port infrastructure and Land Transport Authority systems',
  'Ireland':         'aligning with EU EMPACT law enforcement AI program requirements',
  'Nigeria':         'supporting World Bank ECOWAS trade facilitation and customs modernization mandates',
  'Kenya':           'connecting with East Africa Single Window trade facilitation system',
  'Algeria':         'aligning with African Development Bank road safety and border modernization grants',
  'Poland':          'supporting EU Schengen border compliance and KAS customs digitization requirements',
  'Czech Republic':  'aligning with EU Horizon smart border co-funding requirements',
  'Italy':           'meeting EU ITS Directive standards for motorway ANPR validation backends',
  'Russia':          'supporting Russia-EU border crossing modernization and customs automation',
  'China':           'enabling international port fleet compliance across multi-country shipping corridors',
  'South Korea':     'aligning with ITS Korea smart expressway digitization roadmap',
  'Japan':           'supporting NEXCO ITS upgrade and non-ETC vehicle validation requirements',
  'Colombia':        'enabling LATAM border and airport landside vehicle validation partnerships',
  'Brazil':          'supporting ANTT toll compliance and state transport authority integration',
  'Spain':           'aligning with EUCARIS member state integration and DGT modernization roadmap',
  'Ghana':           'supporting WCO West Africa trade facilitation and AfDB border modernization programs',
  'Romania':         'meeting EU Schengen accession vehicle compliance mandates',
}

// ── Capabilities matched to org type ─────────────────────────────────────
const CAPABILITIES = {
  'Government Agency':        ['Real-time ANPR with 94%+ auto-approval rate', 'INTERPOL and sanctions screening integration', 'Cross-border plate validation in <800ms', 'Full audit trail for every decision', 'Multi-country registry cross-referencing'],
  'Government Ministry':      ['AI document parsing for vehicle registration PDFs', 'Structured data validation against national registry', 'Confidence scoring with explainable decisions', 'Human review queue with SLA enforcement', 'Analytics dashboard with country-level breakdown'],
  'Government Authority':     ['License plate OCR with EasyOCR + image quality scoring', 'Stolen vehicle and fraud flag detection', 'Auto-approval routing at configurable thresholds', 'REST API for integration with existing infrastructure', 'Pilot-ready for USA, UK, Germany, India, UAE'],
  'Federal Authority':        ['Multi-jurisdiction vehicle data harmonization', 'Configurable validation rules per country', 'Cross-agency audit trail and case management', 'Real-time confidence scoring and exception routing', 'GDPR-compliant data handling and storage'],
  'State Government':         ['State RTO registry integration support', 'Insurance and fitness certificate expiry detection', 'VAHAN 4.0 compatible structured data ingestion', 'Human review queue with priority routing', 'Bulk case processing for high-volume validation'],
  'Transport Authority':      ['High-volume ANPR at configurable gantry thresholds', 'Vehicle classification: sedan, SUV, truck, van', 'Congestion zone enforcement decision support', 'Real-time confidence scoring per plate read', 'Analytics: approval rates, processing time, flag trends'],
  'Government Customs':       ['Cross-border document forgery detection', 'PDF customs document parsing and field extraction', 'Sanctions and INTERPOL database flag integration', 'Hard-block routing for critical alerts', 'End-to-end case audit trail for compliance reporting'],
  'Government Revenue':       ['Registration mismatch and expiry detection', 'Bulk structured record validation via API', 'Confidence scoring with reason codes for audit', 'Analytics: revenue risk by country and flag type', 'Human queue for disputed cases with SLA tracking'],
  'Government Smart City':    ['REST API integration with smart city data fabric', 'Real-time vehicle event streaming support', 'Analytics dashboard with live KPIs', 'Configurable auto-approval thresholds', 'Multi-input: image, video frame, PDF, structured data'],
  'Law Enforcement':          ['Sub-second stolen vehicle alert detection', 'INTERPOL and sanctions cross-referencing', 'Mobile ANPR image processing pipeline', 'Hard-block case routing with P1 SLA enforcement', 'Full audit trail for court-admissible evidence'],
  'Supranational Government': ['27-member-state configurable rule engine', 'Harmonized confidence scoring across jurisdictions', 'Audit trail standardization for cross-border compliance', 'Bulk API for high-volume registry validation', 'Analytics: per-country approval rates and flag trends'],
  'Logistics Enterprise':     ['Fleet-wide plate validation via bulk API', 'Multi-country compliance rule engine', 'Real-time exception alerts for expired registrations', 'Cost-per-validation analytics vs manual baseline', 'Integration with existing fleet management systems'],
  'Shipping Enterprise':      ['Container truck and commercial vehicle validation', 'Multi-country compliance across 40+ jurisdictions', 'PDF bill of lading and customs document parsing', 'Port entry/exit audit trail per vehicle', 'Bulk processing: thousands of validations per hour'],
  'Infrastructure Operator':  ['ANPR backend with 91%+ OCR confidence', 'Live registry cross-referencing per plate read', 'False-positive reduction via multi-layer validation', 'Analytics: gantry-level accuracy and throughput', 'REST API for drop-in integration with existing ITS'],
  'Toll Operator':            ['Real-time plate fraud detection at gantries', 'Auto-approval for clean plates, flag for anomalies', 'Dispute resolution case management with audit trail', 'Per-gantry analytics on validation accuracy', 'Image + structured data dual-input pipeline'],
  'Port Authority':           ['Commercial vehicle document validation (PDF + structured)', 'Truck plate ANPR at port entry/exit points', 'Sanctions screening for flagged vehicle owners', 'Port-level analytics: throughput, flags, processing time', 'SLA-enforced human review for blocked vehicles'],
  'Technology Vendor (Partner)': ['White-label REST API for vehicle validation', 'Confidence score + decision reason in every response', 'Configurable thresholds per customer deployment', 'SDK-ready integration in under 2 weeks', 'Co-sell model with revenue sharing available'],
  'FinTech/FASTag':           ['FASTag vehicle-to-registration mismatch detection', 'Sub-500ms validation for toll lane throughput', 'Fraud pattern detection across transaction history', 'Bulk API for 8M+ daily transaction validation', 'Configurable confidence thresholds per lane type'],
  'Municipal Government':     ['City fleet compliance tracking via REST API', 'Parking enforcement plate validation support', 'Smart city transport data integration', 'Analytics: compliance rates by zone and vehicle type', 'Human review queue for disputed municipal cases'],
  'Public Transport':         ['Fleet registration compliance tracking', 'Fitness certificate and insurance expiry alerts', 'Bulk validation for 1,000+ vehicle fleets', 'Analytics: compliance rate trend over time', 'API integration with existing depot management systems'],
}

function getCapabilities(orgType) {
  return CAPABILITIES[orgType] ?? [
    'AI-powered license plate recognition with 91%+ confidence',
    'Multi-input validation: image, video, PDF, structured data',
    'Cross-registry validation with auto-approval routing',
    'Real-time confidence scoring and explainable decisions',
    'Analytics dashboard with live KPIs and export',
  ]
}

function getPain(orgType) {
  return ORG_PAIN[orgType] ?? 'manual vehicle validation bottlenecks, data inconsistency, and lack of real-time compliance visibility'
}

function getCountryCtx(country) {
  return COUNTRY_CONTEXT[country] ?? 'meeting local regulatory and procurement requirements for vehicle validation'
}

// ── Main generator ────────────────────────────────────────────────────────
export function generateEmail(lead) {
  const caps = getCapabilities(lead.org_type)
  const pain = getPain(lead.org_type)
  const countryCtx = getCountryCtx(lead.country)
  const budgetNote = lead.budget_signal ? ` with a confirmed budget of ${lead.budget_signal}` : ''

  const subject = `Vehicle Validation AI for ${lead.organization} — ${lead.budget_signal ?? 'Partnership Opportunity'}`

  const body = `Dear ${lead.name.split(' ')[0]},

I came across ${lead.trigger_event ?? `your organisation's procurement activity around vehicle validation`} and wanted to reach out directly.

At TVVS Data Analytics, we work with government authorities, transport agencies, and logistics enterprises to eliminate ${pain}. Given ${lead.organization}'s mandate${budgetNote}, I believe we are well positioned to deliver measurable impact quickly.

WHAT YOU ARE LIKELY LOOKING FOR
Based on your current initiative, your team needs a system that can:
• Validate vehicle plates, documents, and registry records at scale — without manual bottlenecks
• Flag stolen vehicles, expired registrations, and sanctioned owners in real time
• Produce explainable, auditable decisions that satisfy compliance and procurement reviewers
• Integrate with your existing infrastructure without a multi-year IT program

${lead.hook}

WHAT TVVS CAN DELIVER FOR ${lead.organization.toUpperCase()}
We offer a production-ready AI vehicle validation platform, specifically suited for ${lead.org_type.toLowerCase()} deployments — ${countryCtx}:

${caps.map((c, i) => `  ${i + 1}. ${c}`).join('\n')}

Our platform processes image, video frame, PDF, and structured data inputs through a 3-layer validation pipeline, achieving 94%+ auto-approval rates on clean cases while routing flagged vehicles to a human review queue with SLA enforcement. Average processing time is under 800ms per case.

WHY NOW
${lead.trigger_event ?? 'Your current procurement activity'} signals this is an active priority — not a future roadmap item. We have pilot-ready deployments for ${lead.country}-based organisations and can demonstrate a working system against your use case within 2 weeks.

PROPOSED NEXT STEP
I would like to schedule a 30-minute technical walkthrough tailored to your validation workflow — no slides, just a live demo against scenarios relevant to ${lead.organization}.

Would you be available for a call this week or next? I can also share a detailed capability brief and sample API response for your technical team to review in advance.

Looking forward to connecting.

Best regards,
TVVS Data Analytics Team
vehicle-ai@tvvs.io | www.tvvs.io`

  return { subject, body }
}
