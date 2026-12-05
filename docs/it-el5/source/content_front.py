TITLE = "LogBound: An Offline-First OJT Weekly Report and Daily Time Record (DTR) Monitoring System"

MEMBERS = [
    ("Cartalla, Jesse Aaron D.", "Project Leader; planning and timeline; research; database architecture; development and deployment phase lead"),
    ("Ostonal, Erich", "Planning; research and development; website backend developer; web inspector; web QA"),
    ("Garcia, John Kenneth", "Planning; research and development; network architecture; website backend developer; web QA; documentation lead"),
    ("Guban, Carl Gian", "Database architecture; implementation team"),
    ("Eusebio, Jane Frances", "UI/UX; frontend developer; mobile QA"),
    ("Balansag, Clarisse", "UI/UX; mobile QA"),
    ("Canaria, Maria Isabel", "Design phase lead; network architecture; documentation team"),
    ("Magsalin, Kyle Christian", "Frontend developer; mobile inspector; implementation team"),
    ("Samaniego, Jonard", "Mobile backend developer; implementation team"),
    ("Dalawangbayan, Gomer", "Mobile backend developer; testing phase lead; documentation team"),
]

COVER = {
    "title": TITLE,
    "members": MEMBERS,
    "control": [
        ("Project title", TITLE),
        ("Project group and section", "[Group Number and Section]"),
        ("Report version and date", "1.0 (Rev 1) / [Submission Date]. Evidence cut-off: 2026-12-05."),
        ("Repository location",
         "https://github.com/RN22345/ojt-dtr (private repository, branch claude/project-thread-lmyu3c). "
         "[Read access for the instructor: the group must grant it.]"),
        ("Demonstration or deployment URL",
         "Local deployment only. The admin web app runs with ng serve on localhost:8100. The Android app is a debug APK. "
         "The backend is the Supabase project ojt-dtr-dev (Free plan). There is no production deployment."),
        ("Final file package",
         "OJT-DTR - IT EL5 Technical Report - Rev 1 (DOCX, PDF, Markdown) and the folder docs/it-el5/ "
         "(source, figures, evidence, dashboard)."),
    ],
    "revisions": [
        ["0.9", "2026-12-05", "First complete draft, written from repository evidence only.", "Claude Code (AI-assisted draft)"],
        ["1.0", "[YYYY-MM-DD]", "[Final submitted version, after the group checks every [ ] entry.]", "[Initials]"],
    ],
    "integrity": (
        "Each team member confirms that this report describes the work that the group completed. "
        "The group identifies all external code, data, services, and generated content. "
        "The group used synthetic test data. No real student record is in this report or in the evidence. "
        "The report contains no password, key, or token. "
        "AI coding agents (Claude Code and OpenCode) helped to write code and documents in the repository. "
        "The group must read and confirm each statement before it signs."
    ),
}
