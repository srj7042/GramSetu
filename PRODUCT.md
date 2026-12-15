# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Indian farmers using Android smartphones in outdoor and field daylight, speaking Hindi, Marathi, or English, often with intermittent mobile connectivity and varying digital literacy. Secondary administrative users manage verified schemes, ML models, and agricultural knowledge sources.

## Product Purpose

GramSetu ("Your Farm. Your Benefits. Your Language.") is a multilingual, voice-first agricultural and government-benefit assistance Progressive Web Application (PWA). It enables farmers to register their profile and multiple farm plots, discover verified government schemes with deterministic and explainable eligibility checks, screen crop leaf photos with honest uncertainty handling and expert escalation, and ask questions in their language backed by verified agricultural sources.

## Positioning

Unlike generic chatbots or static government portals, GramSetu enforces zero hardcoded business data, deterministic (non-LLM) scheme eligibility with missing-information detection and official source links, honest crop-model availability states (never fabricating a diagnosis), and offline-first caching of public scheme and crop catalogues without caching sensitive PII.

## Operating Context

- Primary device: Android smartphone browser / installable PWA in outdoor daylight.
- Core workflows:
  1. Language selection (Hindi, Marathi, English) and mobile-number sign-in / registration.
  2. Minimal-typing onboarding (state, district, village, landholding, category, irrigation) without requiring Aadhaar or bank details.
  3. Dashboard hub for Yojana Mitra (schemes), Smart Krishi (crop image check), GramSetu Saathi (voice/text assistant), and Farm Management.
  4. Offline scheme browsing and queued crop photo retry when connectivity drops.

## Capabilities and Constraints

- Tech stack: Next.js App Router, TypeScript, Tailwind CSS v4, FastAPI backend via same-origin `/api/v1/*` BFF proxy, PostgreSQL + `pgvector`.
- Auth & security: `HttpOnly`, `SameSite=Lax` session cookies; no auth tokens in `localStorage`/`sessionStorage`; strict CSP and `X-Frame-Options: SAMEORIGIN`.
- Zero hardcoded business data: languages, crops, schemes, eligibility rules, models, and knowledge sources come from PostgreSQL APIs.
- Honest fallbacks: BHASHINI falls back to browser Web Speech API and text-only input; unavailable crop models or low-confidence predictions clearly warn and route to expert escalation.

## Brand Commitments

- Name: **GramSetu**
- Tagline: **Your Farm. Your Benefits. Your Language.**
- Visual constraint from brief: Warm off-white daylight-legible surfaces, agricultural green primary palette, large tap targets, Devanagari (`हिन्दी`, `मराठी`) + Latin script support, simple iconography.

## Evidence on Hand

- Verified government scheme records (`PM-KISAN`, `PMFBY`, `Namo Shetkari Mahasanman Nidhi`) with official URLs in `SOURCES.md` and `backend/scripts/seed_demo.py`.
- Verified ICAR / Ministry of Agriculture knowledge excerpts indexed in `knowledge_documents` / `knowledge_chunks`.
- Demo farmer account (`9999900001` / `DemoFarmer#2026`) clearly flagged `is_demo=True`.

## Product Principles

1. **Legibility in the field:** High-contrast typography, generous touch targets, and minimal typing for outdoor Android use.
2. **Deterministic trust:** Never guess scheme eligibility or fabricate crop diagnoses; always cite official sources and surface missing information.
3. **Language-first inclusion:** First-class Devanagari and Latin rendering with voice input/output fallbacks.
4. **Honest offline resilience:** Cache public catalogues and app shell safely; never cache private farmer PII or media indiscriminately.

## Accessibility & Inclusion

- Minimum 4.5:1 contrast for body text and 44px+ touch targets for primary actions.
- Full support for Devanagari script (`Noto Sans Devanagari`) alongside Latin.
- Clear focus indicators, keyboard/screen-reader semantics, and voice-first affordances.
