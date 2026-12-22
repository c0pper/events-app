# Tasks

## 1. API email transport and templates

- [ ] 1.1 Add SMTP and link-base settings to `core/config.py`, keep the logging sender when `smtp_host` is empty, and extend `harden_production` to require `smtp_host` and `email_from`; verify settings tests cover production rejection and acceptance.
- [ ] 1.2 Implement `SmtpEmailSender` (STARTTLS/SSL, EmailMessage text+HTML parts) and Italian verification/reset templates returning `(subject, text, html)` with `eventsmobile://...?token=...` links; verify unit tests with a mocked `smtplib.SMTP` check recipients, subject, both bodies and the link token purpose.
- [ ] 1.3 Replace the token-only test capture sender with one recording rendered messages; verify existing auth tests still pass after extracting links.

## 2. API flows

- [ ] 2.1 Add `POST /api/v1/auth/verification-email/request`: generic 200 for every email, sends only for existing unverified password accounts, wired into the resend rate-limit bucket; verify integration tests for unverified/unknown/verified addresses (sender calls and identical responses).
- [ ] 2.2 Make password-reset confirm set `email_verified = True` in addition to password change and token-version bump; verify tests that an unverified account can reset, becomes verified, and old/reused/wrong-purpose tokens return 401 with unchanged hash.
- [ ] 2.3 Add an end-to-end test that extracts the verification link from the signup email, submits its token, and signs the account in; verify the reset link flow likewise from request to confirm.
- [ ] 2.4 Document SMTP variables and the resend endpoint in `services/api/README.md` and `.env.example`; verify names match settings.

## 3. Mobile deep-link plumbing

- [ ] 3.1 Add `"scheme": "eventsmobile"` to `apps/mobile/app.json`; verify `npx expo prebuild --platform android --no-install` regenerates the manifest with the `eventsmobile` intent filter.
- [ ] 3.2 Add pure `parseAccountLink` plus API client functions (`verifyEmail`, `requestVerificationEmail`, `requestPasswordReset`, `confirmPasswordReset`); verify jest unit tests for parsing valid/invalid links and `npm run` typecheck/lint.
- [ ] 3.3 Add the `useAccountLinks` hook (`Linking.getInitialURL` + URL events) wired through `App.tsx`/`EventMapScreen` into `ProfileModal`; verify `npx tsc --noEmit` passes and cold/warm links create the expected pending action.

## 4. Mobile recovery and verification screens

- [ ] 4.1 Add forgot-password view (email → generic confirmation) reachable from sign-in; verify component logic via jest for the API call/mapping and emulator screenshot of the flow.
- [ ] 4.2 Add reset-password view opened by a reset link (new password + validation, success screen returning to sign-in, invalid-token error offering a new request); verify via emulator deep link `eventsmobile://reset-password?token=...` with the dev build.
- [ ] 4.3 Handle verification links (auto-verify → signed-in session; failure → Italian error + resend) and add the resend action on the unverified sign-in error; verify on the emulator using a real token from the API console log (local logging sender) and screenshot both outcomes.
- [ ] 4.4 Update `apps/mobile/README.md` (scheme, recovery flows, email testing locally); verify `npx tsc --noEmit`, `npx expo lint` and `npm test` pass.

## 5. Verification and wrap-up

- [ ] 5.1 Rebuild the Android dev client and run the `android-visual-pass` flows for verify, reset and resend on the emulator; verify screenshots exist for each path and the session persists after verification.
- [ ] 5.2 Run `uv run ruff check .`, `uv run pytest -q` in `services/api` and `npm test` in `apps/mobile`; verify all pass.
- [ ] 5.3 Update the real-email-delivery item in `.scratch/m1/map.md` to done with the commit reference; verify the gap list reflects it.
