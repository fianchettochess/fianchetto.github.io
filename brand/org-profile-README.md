<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://fianchettochess.app/brand/org-banner-dark.svg">
    <img src="https://fianchettochess.app/brand/org-banner-light.svg" alt="Fianchetto Ecosystem" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://fianchettochess.app"><img src="https://img.shields.io/badge/web-fianchettochess.app-0F2E1D?style=flat-square&labelColor=7A5820" alt="Website"></a>
  <a href="https://fianchettochess.app/docs/"><img src="https://img.shields.io/badge/docs-FianchettoKit-1E5C3A?style=flat-square" alt="Documentation"></a>
  <img src="https://img.shields.io/badge/engines-Stockfish%20%7C%20Maia%203%20%7C%20Reckless-2E2419?style=flat-square" alt="Three Engines">
  <img src="https://img.shields.io/badge/privacy-On--device%20%C2%B7%20No%20accounts-7A5820?style=flat-square" alt="Privacy">
</p>

**Fianchetto** is a native, offline-first chess study companion built around one shared Swift core. Three on-device engines — **Stockfish**, **Maia 3**, and **Reckless** — power analysis, consensus annotation, opening repertoires, personalized drills, and physical e-board play across every platform.

---

### Core Architecture & Public Packages

| Package | Role | License |
|---|---|---|
| **[ChessCore](https://github.com/fianchettochess/ChessCore)** | Fast, Foundation-only Swift chess rules, perft move generation, Chess960, FEN/PGN, and UCI parsing | MIT |
| **[BoardKit](https://github.com/fianchettochess/BoardKit)** | Protocol adapters and state reconciliation for Square Off Pro, Chessnut, ChessUp 2, and Millennium boards | MIT |
| **[SwiftStockfish](https://github.com/fianchettochess/SwiftStockfish)** | In-process Stockfish Swift package with C++ UCI bridge and NNUE verification | GPL-3.0 |
| **[SwiftReckless](https://github.com/fianchettochess/SwiftReckless)** | In-process Reckless chess engine Swift package for sharp second-opinion analysis | AGPL-3.0 |
| **[CSQLite](https://github.com/fianchettochess/CSQLite)** | Self-contained SQLite 3 amalgamation Swift package for Apple, Linux, Android, and Windows | Public Domain |
| **FianchettoKit** | Shared product logic: SQLite library store, analysis math, drills, sync, Nearby Play, and `FianchettoFaceC` | GPL-3.0 |

### Faces Over One Core

| Platform | Stack |
|---|---|
| **Apple** (`macOS`, `iPadOS`, `iOS`) | SwiftUI + `FianchettoKit` + Core ML + CloudKit |
| **Windows** | WinUI 3 (C#) + `FianchettoFaceC.dll` + ONNX Runtime |
| **Android** | Swift / SkipFuse + `FianchettoKit` + ONNX Runtime |
| **Linux** | GTK 4 + libadwaita + `FianchettoKit` |
| **CLI** | Headless Swift tools for annotation, Elo estimation, Maia inference, and backup verification |

---

<p align="center">
  <sub>© 2026 Jared Brewer · <a href="https://fianchettochess.app">fianchettochess.app</a> · <a href="https://fianchettochess.app/privacy.html">Privacy Policy</a></sub>
</p>
