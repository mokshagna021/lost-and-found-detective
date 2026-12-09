# Hackathon Judge Demonstration Guide — The Lost & Found Detective

Follow this 13-step walkthrough to demonstrate the complete end-to-end AI workflow:

1. **Landing Page (`/`)**: Introduce campus lost & found chaos and show the interactive AI Matching Demonstration widget + sample statistics.
2. **Student Login (`/auth`)**: Click **Demo Student** (`student@campus.demo`) and navigate to **Report Lost Item** (`/report-lost`).
3. **Submit Lost Report**: Report a lost item (e.g., *Brass Keys on Cyan Lanyard*, upload a photo, and enter confidential verification clues). Notice the unique `LST-...` ID and immediate 7-stage investigation redirect.
4. **Finder Login (`/auth`)**: Sign out, click **Demo Finder** (`finder@campus.demo`), and open **Report Found Item** (`/report-found`). Notice the privacy warning preventing finders from exposing ID/card numbers.
5. **Submit Found Report**: Submit the matching found item with a photo and safe handover location.
6. **AI Detective Investigation Center (`/investigation`)**: Inspect the Vision Detective Agent output (detected object, colours, brand, distinguishing features), Description Analysis Agent keywords/synonyms, and the 7-stage timeline.
7. **Smart Match Results (`/matches`)**: Show the weighted breakdown (Visual 30%, Description 25%, Features 20%, Location 10%, Time 10%, Category 5%) and clear AI reasoning without exposing any private user data.
8. **Trigger Ownership Verification**: Click **Request Verification** / **Verify Ownership** on the match to launch Ownership Verification Agent.
9. **Answer Private Questions (`/verification`)**: Sign in as Student (`student@campus.demo`) and answer the generated non-leading private questions (note that reference answers are encrypted and never visible).
10. **High-Risk Policy Demo**: Also show seeded Scenario 4 (`VER-DEMO-ID04`), where competing Identity Card reports automatically require Administrator `Manual Review Required`.
11. **Notifications Center (`/notifications`)**: Show deduplicated alerts delivered to owner and finder.
12. **Recovery & Handover Tracking (`/recovery`)**: Schedule a handover at **Campus Security Desk (Main Gate)**, confirm receipt as Student, and confirm handover as Finder (`HANDOVER SCHEDULED → RECOVERED`).
13. **Administrator Control Center (`/admin`)**: Sign in as **Demo Admin** (`admin@campus.demo`) to show updated recovery statistics, hot campus locations chart, agent activity logs, duplicate checks, and JSON audit export.
