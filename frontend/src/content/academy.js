// Words from JWR's own front-end prototype, used with JWR's permission.
// Pages here are information only: nothing is saved or checked, so they need no server code.

export const PROMISE =
  "Every client deserves the same level of respect, reliability, attention and quality of care, regardless of which JWR caregiver walks through their door.";

export const CARE = [
  {
    letter: "C", title: "Consistent",
    text: "Arrive prepared, follow the service plan and provide dependable care every shift.",
    example: "Read the current service plan before starting the agreed tasks.",
    ask: "Can my client depend on me?",
  },
  {
    letter: "A", title: "Accountable",
    text: "Communicate, document accurately, take responsibility and follow through.",
    example: "If delayed, update the office and record your actual arrival time.",
    ask: "Am I doing what I said I would do?",
  },
  {
    letter: "R", title: "Respectful",
    text: "Protect client dignity, privacy, preferences and independence.",
    example: "Ask permission and respect a client’s choice to wait.",
    ask: "Am I treating my client with the dignity they deserve?",
  },
  {
    letter: "E", title: "Empathetic",
    text: "Listen, demonstrate patience and understand each client’s individual needs.",
    example: "Acknowledge frustration and ask how the client would like you to help.",
    ask: "How would I feel in their situation?",
  },
];

// Orientation modules grouped by topic: [title, first module, last module]
export const TOPICS = [
  ["Who is JWR?", 1, 3],
  ["Preparing for work", 4, 6],
  ["Working with clients", 7, 9],
  ["Safety and handoff", 10, 11],
  ["First shift and final assessment", 12, 13],
];

// The cards on the start page. "page" is the screen the card opens.
export const AREAS = [
  { page: "orientation", title: "Employee orientation", image: "training", label: "Required",
    text: "Get to know JWR, finish each chapter in order and complete your supervisor review." },
  { page: "simulations", title: "Care simulations", image: "alex-door", label: "Coming soon",
    text: "Explore a client's home, make choices and see the visit from their perspective." },
  { page: "training", title: "Essential caregiver training", image: "mae", label: "After orientation",
    text: "Find standard training topics, classes and the proof HR needs." },
  { page: "education", title: "Continuing education", text: "See the refresher topics JWR has proposed." },
  { page: "development", title: "Professional development", text: "Preview the proposed recognition levels." },
  { page: "resources", title: "Resource center", text: "Find policies, forms, the CARE guide and helpful videos." },
];

export const QUICK_LINKS = [
  ["compliance", "New compliance"],
  ["in-service", "In-service training"],
  ["policies", "Policies and forms"],
  ["videos", "Helpful videos"],
];

const SOON = "Coming soon";

// One entry per information page. InfoPage.jsx draws them all the same way.
export const PAGES = {
  simulations: {
    title: "Care simulations",
    intro: "Explore a fictional visit at your own pace. Practice is separate from your required orientation.",
    sections: [
      { title: "Tuesday with Alex", pill: SOON,
        text: "Find eight clues in Alex's home. Respond to a declined shower, see how your words felt and build a visit note from what happened." },
      { title: "Your first shift", pill: SOON,
        text: "Take an assignment, handle a change of plans and work through a late handoff. Each decision affects what happens next." },
      { title: "Practice visits", pill: SOON, text: "Short visits covering everyday situations in a client's home." },
    ],
  },
  training: {
    title: "Essential Caregiver Training",
    intro: "Training opens after your supervisor approves your orientation. HR tracks certificates and hands-on classes separately.",
    sections: [
      { title: "Online topics", pill: SOON, items: [
        "Blood Borne Pathogen and Infection Control",
        "Corporate Compliance",
        "Cultural Competency and Diversity",
        "De-Escalation Skills",
        "Environmental Safety",
        "First Aid",
        "HIPAA Privacy and Security",
        "Limited English Proficiency",
        "Person-Centered Planning",
        "Trauma-Informed Care",
      ] },
      { title: "Classes arranged by HR",
        text: "HR arranges assigned classes and collects completion proof. Basic Health & Meds is taken before giving medications if assigned. The Medication Refresher class is due two years later. If assigned CPR Skills Demonstration, complete First Aid first and bring the certificate. Recipient Rights begins with a Zoom orientation, followed by a refresher test one year later and annually thereafter." },
      { title: "Your training record", text: "A passing online quiz score is 80% or higher. Keep every result and your First Aid certificate for HR.",
        link: ["/brand/training-record.pdf", "Open the Caregiver Training and Test Record (PDF)"] },
    ],
  },
  education: {
    title: "Continuing education",
    intro: "Topics JWR has proposed for future refreshers. They are still being reviewed.",
    sections: [{ title: "Proposed topics", pill: "Pending JWR review", items: [
      "Employee orientation requirements",
      "Continuing education",
      "Caregiver competency",
      "Attendance and reliability",
      "Dress code and personal hygiene",
      "Professional boundaries",
      "Cellphone and social media use",
      "Infection prevention",
      "Bloodborne pathogens",
      "Emergency response",
      "Dementia and Alzheimer’s care",
      "Diabetes awareness",
      "Fall prevention",
      "Wheelchair and mobility assistance",
      "Client refusal of care",
      "Incident reporting",
      "Transportation safety",
      "Workplace violence",
      "Fraud prevention",
      "Cybersecurity and responsible AI use",
      "Harassment, discrimination and retaliation",
      "Employee policy acknowledgments",
    ] }],
  },
  development: {
    title: "Professional development",
    intro: "JWR will define formal recognition and advancement. No credentials are issued here.",
    sections: [{ title: "Proposed recognition levels", pill: "Pending JWR review",
      items: ["JWR Caregiver", "JWR Advanced Caregiver", "JWR CARE Excellence", "JWR Caregiver Mentor"] }],
  },
  policies: {
    title: "Policies, procedures and forms",
    intro: "Policy numbers and titles for reference. Ask your supervisor for the approved procedure.",
    sections: [
      { title: "Forms", link: ["/brand/training-record.pdf", "Open the Caregiver Training and Test Record (PDF)"] },
      { title: "Policy list", pill: "Pending JWR review", items: [
        "1.10 · Mission, Vision and Values",
        "1.50 · Operating and service hours",
        "1.60 · Staffing and staff structure",
        "1.70 · Roles and responsibilities of Manager/Administrator",
        "2.10 · Services Provided",
        "2.10.10 · Personal Care Services",
        "2.10.20 · Homemaker Services",
        "2.10.30 · Companion/Sitter Services",
        "2.10.40 · Respite Services",
        "2.10.50 · Friendly Reassurance Services",
        "2.10.60 · Chore Services",
        "3.20 · Client Notification of Change in Service",
        "3.30 · Withdrawal and Termination of Services",
        "3.140 · Managing Clients’ Finances and Property",
        "3.140.10 · Legal Issues Regarding Clients’ Finances and Property",
        "3.140.20 · Allegations of Financial/Property Misuse",
        "3.150 · Safe Storage of Medications",
        "3.160 · Client Abuse",
        "3.180 · Confidentiality and Privacy of Client Information",
        "3.210.10 · Records Kept in Clients’ Homes",
        "3.210.40 · Client Access to Information",
        "4.200 · Drugs and Alcohol",
        "7.10 · Continuous Quality Improvement",
      ] },
    ],
  },
  compliance: { title: "New compliance", intro: "New or updated compliance assignments will be listed here.",
    sections: [{ title: "Nothing posted yet", pill: SOON }] },
  "in-service": { title: "In-service training", intro: "Staff in-services and session materials will be listed here.",
    sections: [{ title: "Nothing posted yet", pill: SOON }] },
  videos: { title: "Helpful videos", intro: "Approved demonstrations and refresher videos will be listed here.",
    sections: [{ title: "Nothing posted yet", pill: SOON }] },
};
