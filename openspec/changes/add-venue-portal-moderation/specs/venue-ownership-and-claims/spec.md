# Spec Delta

## Purpose

Defines how Venue Manager accounts become linked to Venues through submissions or claims, how admin approval grants verification and publishing rights, and how many-to-many ownership is stored and audited.

## ADDED Requirements

### Requirement: Venue Managers can submit a new Venue or claim an existing Venue

An authenticated account acting as a Venue Manager SHALL be able to submit a new Venue profile or claim an existing canonical Venue through the portal. Both create a pending submission (claim) record; a pending Venue MUST NOT be shown as verified to Consumers, and submission or claim alone MUST NOT allow publishing Events publicly.

#### Scenario: Submitting a new Venue creates a pending Venue and claim
- **WHEN** an authenticated account submits a new Venue profile
- **THEN** the Venue is stored with pending verification and a pending create claim is recorded for that manager

#### Scenario: Claiming an existing Venue records a pending claim
- **WHEN** an authenticated account claims an existing canonical Venue
- **THEN** a pending claim for that Venue and manager is recorded without changing the Venue's verified status

### Requirement: Admin approval links managers to Venues and grants publishing rights

Approving a claim SHALL mark the Venue verified and create an approved manager link between the account and the Venue, after which that manager's Event creates and edits for the Venue publish immediately. Rejecting a claim MUST require a reason, store it for the manager to see, and grant no link or publishing right.

#### Scenario: Approved claim grants publishing rights
- **WHEN** an admin approves a pending claim
- **THEN** the Venue becomes verified, the manager link is stored, and a subsequent manager-created Event for that Venue is published immediately and audited

#### Scenario: Rejected claim stores a visible reason
- **WHEN** an admin rejects a pending claim with a reason
- **THEN** the claim status becomes rejected with that reason, the manager sees it on the dashboard, and no link or publishing right exists

### Requirement: Venue ownership is many-to-many

A Venue SHALL support multiple approved managers and a Venue Manager SHALL be able to manage multiple approved Venues. Duplicate pending claims for the same Venue and account MUST be rejected or merged, and every link/claim change MUST be recorded in the audit log.

#### Scenario: Second manager can be approved for the same Venue
- **WHEN** a second account's claim for an already verified Venue is approved
- **THEN** both managers are approved for that Venue and each can manage its Events

#### Scenario: One manager approves venues across multiple Venues
- **WHEN** the same account is approved for two different Venues
- **THEN** both Venue links exist and manager screens cover both Venues

#### Scenario: Duplicate pending claim is prevented
- **WHEN** a manager submits a second pending claim for the same Venue
- **THEN** no duplicate pending claim is created and the existing one is returned or an error explains it

### Requirement: Ownership and claim changes are audited

Every venue submission, claim, approval, rejection and manager link change SHALL create an audit log entry with actor, action, target Venue/claim and relevant details.

#### Scenario: Approval writes an audit entry
- **WHEN** an admin approves a claim
- **THEN** an audit entry records the admin actor, the approval action and the claim and Venue identifiers
