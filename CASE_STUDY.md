# Movie Vibe — Full Product Case Study & Interactive Prototype

## 1. Project Overview & Creative Intent
**Movie Vibe** is an emotion-first, sensory-driven web application designed for film lovers, cinephiles, and casual viewers experiencing decision fatigue. Moving away from rigid genre grids, Movie Vibe curates movies based on **9 distinct emotional vibes**, **regional language preferences**, and **OTT streaming availability**, while serving as a community platform for **Polaroid scene reviews featuring iconic dialogues**.

---

## 2. Stage Gate Protocol Implementation Summary

| Phase | Milestone | Primary Deliverables | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Narrative & Objectives | [NARRATIVE_OBJECTIVES.md](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/NARRATIVE_OBJECTIVES.md) | ✅ Completed |
| **Phase 2** | Empathy & UX Modeling | [UX_RESEARCH.md](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/UX_RESEARCH.md) | ✅ Completed |
| **Phase 3** | Information Architecture & Taxonomy | [IA_SPEC.md](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/IA_SPEC.md) | ✅ Completed |
| **Phase 4** | User Flows & Wireframes | [WIREFRAMES.md](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/WIREFRAMES.md) | ✅ Completed |
| **Phase 5** | Visual Design System & Tokens | [DESIGN_SYSTEM.md](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/DESIGN_SYSTEM.md) | ✅ Completed |
| **Phase 6** | Interactive Prototype & Code | [index.html](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/index.html), [styles.css](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/styles.css), [app.js](file:///Users/harshitha/Documents/RPromitha_BD-24-9209/app.js) | ✅ Completed |

---

## 3. Key UX Features Built in the Interactive Prototype

1. **Interactive Entry Gateway**:
   - Asks *"Are you in a specific mood today?"*
   - `[ YES, I HAVE A VIBE ]`: Unlocks the 9 Vibe categories, language filters, and OTT badges.
   - `[ NO, SHOW ME TOP 5 PICKS ]`: Instant fallback spotlighting today's top 5 curated recommendations.

2. **9 Core Vibe Taxonomy**:
   - 🛋️ *Comforting*, ⚡ *High Energy*, 🌙 *Low Energy*, 👨‍👩‍👧‍👦 *Family Time*, 💌 *In the Mood for Love*, 😂 *Hilarious*, 🥂 *Weekend Vibe*, 🌿 *Refreshing*, 🍿 *Horror / Thriller*.

3. **OTT Availability Indicators**:
   - Non-clickable, high-contrast visual badges (`▶ Netflix`, `▶ Prime Video`, `▶ Aha`, `▶ Hotstar`, `▶ Zee5`) displayed directly on each movie card.

4. **Polaroid Scene Reviews**:
   - Off-white polaroid cards featuring high-res movie stills, iconic dialogue quotes in editorial serif typography, 5-star ratings, and interactive like counts.

5. **Direct "Write Vibe Review" Modal**:
   - Movie Vibe cards feature a `[ ✍️ Write Vibe Review ]` button that opens a prefilled modal for adding a scene still, famous quote, and 5-star vibe check.

6. **Watchlist Side Drawer**:
   - Slide-out side drawer tracking saved movie posters with quick removal options and badge counter in the navbar.

---

## 4. Technical Architecture
- **HTML5**: Semantic scaffolding with responsive layout containers.
- **CSS3**: Custom properties for Cinematic Dark Mode (`#0A0B10`), glowing poster card effects, and editorial serif typography.
- **JavaScript (ES6)**: State-driven filtering engine for vibes, languages, OTT platforms, watchlist drawer state, and real-time community review additions.

---

## 5. Visual Case Study & Vintage Aesthetic Direction
View the interactive case study & 6-screen layouts in [case-study.html](case-study.html).

- **Problem Solving:** Eliminates OTT choice paralysis, bridges the gap between cold genres and human moods, adds emotional context to star ratings, and surfaces streaming availability (`Hotstar`, etc.) directly on the card.
- **Target Audience:** Overwhelmed everyday streamers (18–35), aesthetic cinephiles sharing "Drops," and occasion/multi-language groups (`Family Time`, `Weekend Vibe`, `Select specific language`).
- **Design Process & Sensory Direction:** Combines **Dark Cinematic Mode**, **Editorial Serif** typography, ambient **Soundscapes**, and analog **35mm Film Parchment**, **Taped Lined Notebook Paper**, and **Retro Gold Camera** framing.
- **User Flow:** `Main` → `Find Your Vibe` (9 Moods) or `I Don't have any specific Vibe` → `Today's Top 5 Picks` (3 + 2 grid) → `Movie Vibe Card` → `Drops & Reviews` & `Profile`.
