# Backend test prune, designer-portal

On 2026-12-12 the owner asked for the tests to be cut to what is absolutely required. A backend test
stays only if its failure would mean a real user-visible bug, data loss, or a security or privacy
hole that no other remaining test would catch. The KEEP rules this page cites:

1. security, auth, permissions, roles, privacy, two-step, and the Aadhaar flags (default off);
2. data integrity: migrations, writes, updates, deletes, sync and the offline queue, imports and exports, backups, uploads and media keys;
3. contracts between the clients and the backend, and the shared files kept in parity across the portals;
4. the trace engine conformance set and parity (not touched here);
5. one happy path and the key failure path of each critical journey;
6. one regression test per bug that reached production, when nothing else covers it;
7. the static guards the owner's rules need.

Everything else went: assertions on source text, copy and wording, layout and colour, framework or
library behaviour, helpers already exercised through a public path, exhaustive variants, the same
rule tested at several layers, and performance or query-count checks. Literal parametrize lists of
ordinary checks were cut to three representative cases, keeping a contrasting case where the list
held one; lists that are the only guard of a permission, deny-list, redaction or legal-floor datum
were left whole, and lists built from constants were not touched.

Counts are test functions (`def test_`), read from the syntax tree; parametrize cases are not counted.

## Before and after

| Area | Files before | Files after | Tests before | Tests after |
|---|---:|---:|---:|---:|
| Sign-in, passwords, two-step, providers and Aadhaar | 34 | 31 | 494 | 267 |
| Permissions, role ladder, access gate, rosters and privacy | 26 | 24 | 415 | 170 |
| Platform: rate limits, proxies, idempotency, bounds, exports, request contract | 49 | 34 | 368 | 126 |
| AI features, providers, model downloads and allowances | 25 | 24 | 665 | 140 |
| Transcription, consent, dictation and subtitles | 29 | 27 | 523 | 164 |
| Media, uploads, storage and signing | 24 | 23 | 312 | 130 |
| Questionnaire | 28 | 26 | 331 | 138 |
| Questionnaire v2, instruments, workbooks and interviews | 1 | 1 | 2 | 2 |
| Reports (A to O) | 24 | 20 | 420 | 59 |
| Data report, exports, packs, schedules and shares | 34 | 31 | 417 | 114 |
| Annual plan, sanction orders, ministry dashboard and exports | 29 | 25 | 453 | 153 |
| Badges, designer roster, inspectors, oversight, census, usage and digests | 20 | 20 | 446 | 166 |
| Design workshop access, approvals, grants, review loop and viewers | 23 | 22 | 444 | 174 |
| Stages, custom sections, ratings, reviews, tasks and workshop scope | 36 | 32 | 616 | 223 |
| Record writes, replay, preconditions, completeness and reference carry | 15 | 14 | 373 | 95 |
| Vocabularies, provenance, ledger, measurements, rich text and tool links | 15 | 15 | 398 | 101 |
| Artisans, cards, duplicates, merges and crafts | 14 | 13 | 186 | 91 |
| Cross-portal identity, search, cards, codes, feeds and field voices | 14 | 14 | 235 | 101 |
| Search, datasets, mail, notifications, feedback and maps | 33 | 29 | 393 | 127 |
| Left untouched (owned by other lanes) | 22 | 22 | 188 | 188 |
| **Total, backend/tests** | **495** | **447** | **7679** | **2729** |

The script self-tests that CI runs by name were trimmed too and are counted separately:

| File | Tests before | Tests after | Kept, and why |
|---|---:|---:|---|
| scripts/tools/test_strip_comments.py | 36 | 11 | KEEP 7: one case per language family, the exclusions, lex errors and the repository sweep for the no-comments guard |
| scripts/ci/test_failing_first.py | 16 | 3 | KEEP 6: the proof verdicts of the failing-first runner (proven, proves nothing, fails at head) |
| scripts/release_gate/test_gate.py | 5 | 2 | KEEP 1: the release gate only reads and refuses a write before it is sent to production |

Left untouched on purpose: the data explorer endpoint tests (`test_data_explorer_*`, `test_data_overview.py`,
`test_data_locate_*`, `test_data_transcripts_*`, `test_cross_portal_explore_peer.py`) belong to the
performance lane, and `test_trace_engine_parity.py` belongs to the trace engine parity lane.

## Shared files and support code

- Test files hashed by a shared manifest were edited in designer-portal and copied byte for byte to
  documentation-portal; `shared/transcription.sha256`, `shared/questionnaire.sha256`,
  `shared/field-voices.sha256` and `shared/data-report.sha256` were rewritten to match.
- Every module that declared an `anyio_backend` fixture still declares it, so async tests keep running on asyncio only.
- Removed because nothing reads them any more: the conftest constant `DATABASE_URL_WAS_EXPORTED`, `_REL_NS` in
  `report_fixtures.py`, `data/uidai_secure_qr_sample_v1_2019.txt`, and the transcript fixtures
  `gemini_ask_uncited.json` and `gemini_translate_retry.json`.
- `failing_first.json` and the targeted lists still name only tests that exist; every failing-first proof was kept.

## Sign-in, passwords, two-step, providers and Aadhaar

34 files and 494 tests before; 31 files and 267 tests after.

### Deleted files

- `test_auth_route_surface.py`: route table shape (2 tests)
- `test_roster_names_and_sign_ins.py`: payload display names and sign-in stamps (9 tests)
- `test_session_details_conflict.py`: conflict helper covered by test_session_details_version_db (7 tests)

### Deleted tests

`test_aadhaar_api.py`

- `test_self_offline_zip_with_mobile_check`: offline zip happy path, covered by test_aadhaar_offline
- `test_offline_zip_refusals`: zip refusals, covered by test_aadhaar_offline
- `test_name_mismatch_waits_for_an_admin`: same mismatch rule as test 14

`test_aadhaar_fingerprint.py`

- `test_the_fingerprint_is_hmac_sha256_of_the_twelve_digits_in_lower_case_hex`: formula detail covered by test 2
- `test_the_cross_portal_module_uses_this_key_and_this_column`: internal wiring
- `test_a_different_key_gives_a_different_fingerprint`: HMAC key property, library behaviour
- `test_seal_leaves_a_payload_without_the_number_alone`: no-op path
- `test_a_legacy_row_re_sending_its_own_number_gains_the_columns_without_a_retraction`: legacy-row path of the seal covered by tests 9 and 12

`test_aadhaar_kms_signing.py`

- `test_the_boot_check_accepts_the_matching_key_and_certificate`: happy path covered by test 1
- `test_the_public_key_is_fetched_from_kms_once_and_then_kept`: key caching
- `test_only_pkcs1_v15_is_signed`: settings and loader plumbing
- `test_the_loader_takes_the_kms_key_and_certificate_instead_of_the_pfx`: settings and loader plumbing
- `test_with_a_kms_key_the_settings_want_its_certificate_and_not_a_pfx`: settings and loader plumbing

`test_aadhaar_log_retention.py`

- `test_two_years_is_two_calendar_years_and_29_february_is_safe`: date arithmetic
- `test_the_worker_hook_runs_at_most_once_a_day`: scheduler cadence

`test_aadhaar_names.py`

- `test_the_rule_never_repeats_a_name`: tokeniser internals
- `test_tokens_drop_honorifics_but_never_everything`: tokeniser internals

`test_aadhaar_offline.py`

- `test_every_pinned_certificate_matches_its_manifest_fingerprint_and_names_its_source`: certificate manifest bookkeeping, covered by test 2
- `test_unversioned_v1_layout_verifies_too`: legacy QR layout variant
- `test_a_year_only_date_of_birth_is_kept_as_a_year`: date-of-birth format
- `test_a_qr_longer_than_pythons_int_parsing_cap_still_decodes`: integer parsing detail
- `test_qr_age_limit_applies_only_when_configured`: optional age limit config
- `test_uidais_official_2019_sample_decodes_but_is_signed_by_no_published_certificate`: UIDAI sample decoding
- `test_rsa_sha256_signed_xml_also_verifies`: signature algorithm variant
- `test_mobile_and_email_are_checked_only_when_typed`: optional contact check

`test_aadhaar_offline_xml_bounded.py`

- `test_the_offline_zip_is_verified_off_the_event_loop`: event-loop placement, performance

`test_aadhaar_online.py`

- `test_otp_request_carries_the_vid_type_and_zero_routing_digits`: UIDAI routing digits
- `test_otp_request_routes_on_the_first_two_digits_of_an_aadhaar`: UIDAI routing digits
- `test_uidai_error_codes_map_to_plain_messages`: error wording
- `test_an_operator_problem_never_shows_the_resident_a_code`: error wording
- `test_otp_request_refusal`: failure paths covered by test 5
- `test_timeout_is_a_503_with_an_alternative`: failure paths covered by test 5
- `test_ekyc_returns_uidais_name_year_and_gender`: eKYC happy path
- `test_ekyc_needs_its_own_licence_and_url`: settings plumbing
- `test_boot_opens_the_pfx_and_the_pinned_uidai_certificate`: settings plumbing

`test_account_provisioning.py`

- `test_the_first_sign_in_flag_is_on_unless_the_provisioner_says_otherwise`: default flag value
- `test_an_admin_may_still_readmit_a_barred_address`: allowed-path variants
- `test_a_ministry_admin_corrects_a_name_and_an_address`: allowed-path variants
- `test_an_admin_may_still_move_a_designer_onto_an_ended_empanelment`: allowed-path variants
- `test_a_master_admin_mints_a_link_for_an_admin`: allowed-path variants
- `test_asking_an_account_to_change_its_password_leaves_the_password_alone`: flag and echo edge cases
- `test_the_flag_cannot_be_raised_on_an_account_with_no_password`: flag and echo edge cases
- `test_a_ministry_admin_cannot_change_a_capability_but_may_echo_one`: flag and echo edge cases
- `test_a_ministry_admin_cannot_move_a_designer_onto_an_ended_empanelment`: more variants of the address and empanelment move rules
- `test_a_ministry_admin_cannot_move_a_suspended_account_onto_a_planted_address`: more variants of the address and empanelment move rules
- `test_a_ministry_admin_cannot_move_a_rejected_account_to_a_fresh_address`: more variants of the address and empanelment move rules
- `test_a_ministry_admin_cannot_move_a_designer_off_an_ended_empanelment`: more variants of the address and empanelment move rules
- `test_an_admin_may_move_a_barred_account_and_the_bar_goes_with_it`: more variants of the address and empanelment move rules
- `test_a_ministry_admin_cannot_end_an_empanelment_by_moving_an_account_onto_it`: more variants of the address and empanelment move rules
- `test_an_admins_same_move_carries_the_ending_onto_the_active_empanelment`: more variants of the address and empanelment move rules
- `test_the_link_is_an_invitation_until_the_account_is_used`: link variants covered by tests 22 and 27
- `test_a_google_account_with_no_password_gets_no_link`: link variants covered by tests 22 and 27
- `test_a_link_for_nobody_is_a_404`: link variants covered by tests 22 and 27
- `test_tiers_that_cannot_provision_issue_no_links`: link variants covered by tests 22 and 27
- `test_google_on_a_password_account_keeps_the_password_the_provider_and_the_name`: Google sign-in variants covered by tests 34, 53 and 54
- `test_google_finds_the_password_account_under_another_spelling_of_the_mailbox`: Google sign-in variants covered by tests 34, 53 and 54
- `test_the_sign_in_fold_answers_exactly_what_the_sweep_answered`: Google sign-in variants covered by tests 34, 53 and 54
- `test_a_google_only_account_signs_in_exactly_as_before`: Google sign-in variants covered by tests 34, 53 and 54
- `test_google_only_admits_the_address_and_creates_no_account`: Google sign-in variants covered by tests 34, 53 and 54
- `test_google_only_follows_the_access_screens_gate`: Google sign-in variants covered by tests 34, 53 and 54
- `test_google_only_writes_through_a_legacy_spelling_of_the_mailbox`: Google sign-in variants covered by tests 34, 53 and 54
- `test_the_script_dry_run_writes_nothing`: script plumbing
- `test_the_script_creates_the_account_the_route_would`: script plumbing
- `test_the_script_can_make_the_password_final`: script plumbing
- `test_a_promotion_waits_even_when_the_typed_password_was_not_flagged`: promotion variants
- `test_a_promotion_goes_ahead_once_the_owner_chose_the_password`: promotion variants
- `test_a_provisioner_may_withdraw_a_required_change`: promotion variants
- `test_a_correction_onto_a_legacy_address_in_another_letter_case_is_a_duplicate`: duplicate and bar variants of tests 8 and 17
- `test_an_admins_correction_bars_the_new_mailbox_and_leaves_the_old_one_barred`: duplicate and bar variants of tests 8 and 17

`test_account_security_review.py`

- `test_the_client_address_is_never_the_caller_typed_left_entry`: forwarded-address trust, covered by test_forwarded_client_trust
- `test_a_forged_left_entry_does_not_buy_a_fresh_bucket`: forwarded-address trust, covered by test_forwarded_client_trust
- `test_behind_cloudfront_the_client_is_second_from_the_right`: proxy hop variants
- `test_a_chain_shorter_than_the_proxies_falls_back_to_the_socket_peer`: proxy hop variants
- `test_password_notices_say_what_happened_and_what_to_do`: notice wording
- `test_a_first_password_ends_tokens_that_carry_no_fingerprint`: same rule as test 7
- `test_an_administrators_temporary_password_and_a_link_redemption_notify_the_owner`: notification variants
- `test_without_mail_a_change_still_succeeds`: notification variants
- `test_self_service_links_do_not_spend_the_administrators_budget`: budget bookkeeping
- `test_administrator_links_do_not_spend_the_self_service_budget`: budget bookkeeping

`test_auth_identity_and_password_links.py`

- `test_normalise_phone`: normaliser formatting
- `test_normalise_empanelment_no`: normaliser formatting
- `test_looks_like_email`: normaliser formatting
- `test_a_freshly_minted_token_verifies`: happy path covered by redemption tests
- `test_two_separators_are_refused`: malformed-token variants
- `test_nothing_at_all_is_missing_not_malformed`: malformed-token variants
- `test_an_account_with_no_password_digests_a_sentinel`: sentinel detail
- `test_the_invitation_lifetime_is_longer_than_the_reset_lifetime`: link lifetime and shape details
- `test_the_link_carries_the_token_and_nothing_else_does`: link lifetime and shape details
- `test_two_links_for_one_account_in_the_same_second_are_two_different_tokens`: link lifetime and shape details
- `test_the_account_budget_is_spent_and_refunded`: budget bookkeeping
- `test_the_link_purpose_follows_whether_anybody_has_used_the_account`: link purpose and flag variants
- `test_a_link_whose_issuer_was_outranked_reads_as_withdrawn`: link purpose and flag variants
- `test_a_temporary_password_is_the_flag_on_an_account_that_has_one`: link purpose and flag variants
- `test_the_users_audit_line_can_name_every_field_a_patch_accepts`: audit field list
- `test_google_signs_in_to_the_one_password_account_on_its_mailbox`: Google sign-in display variants
- `test_a_google_sign_in_keeps_the_name_an_administrator_typed`: Google sign-in display variants
- `test_the_seed_script_resets_only_the_master_admin_and_every_password_it_writes_is_temporary`: seed script
- `test_a_password_too_long_to_check_is_simply_wrong`: oversized password variant
- `test_a_row_a_sign_in_writes_in_the_race_takes_the_bar_instead`: race variant of test 39
- `test_a_record_of_any_other_shape_passes_the_filter_untouched`: filter no-op path
- `test_the_provisioning_script_still_names_the_option_at_fault`: script message
- `test_the_body_check_answers_exactly_what_the_query_check_answers`: same door rule as test 52
- `test_a_body_with_no_token_is_missing_as_a_query_with_none_is`: same door rule as test 52

`test_auth_limitations.py`

- `test_without_a_key_values_are_legacy_and_still_open`: legacy no-key path
- `test_a_malformed_key_stops_the_boot_with_the_settings_name`: boot messages and config defaults
- `test_url_safe_and_unpadded_keys_are_the_same_key`: boot messages and config defaults
- `test_boot_without_a_key_warns_and_carries_on`: boot messages and config defaults
- `test_boot_with_a_key_names_values_still_under_old_keys`: boot messages and config defaults
- `test_the_forwarded_hop_default_is_two`: boot messages and config defaults
- `test_a_hop_count_without_cloudfront_is_warned_once`: boot messages and config defaults
- `test_the_first_password_code_budget_is_five_on_its_own_counter`: constants
- `test_no_proof_is_asked_to_confirm_with_the_provider`: constants
- `test_a_google_token_that_does_not_verify_is_a_400_not_a_401`: status code choice
- `test_a_fresh_microsoft_code_sets_the_password`: provider variants of test 17
- `test_a_fresh_yahoo_code_sets_the_password`: provider variants of test 17
- `test_a_right_code_moves_a_legacy_secret_to_the_current_key`: key migration detail
- `test_the_backfill_is_a_dry_run_by_default_and_idempotent`: backfill and census scripts
- `test_the_backfill_prints_counts_only_and_refuses_without_a_key`: backfill and census scripts
- `test_the_census_counts_versioned_values_even_when_they_no_longer_open`: backfill and census scripts
- `test_a_code_without_a_proof_spends_nothing`: budget bookkeeping
- `test_a_microsoft_proof_survives_a_wrong_code_without_a_second_redemption`: budget bookkeeping

`test_change_password_budget.py`

- `test_the_owner_changing_their_own_password_is_charged_nothing`: no-charge paths
- `test_an_account_with_no_password_is_told_so_and_charged_nothing`: no-charge paths

`test_forgot_password_and_account_help.py`

- `test_without_mail_nothing_is_sent_and_the_answer_is_the_same`: mail-off path
- `test_the_per_connection_limit_is_a_429_and_a_malformed_address_a_422`: connection limit, covered by test_rate_limit
- `test_the_audit_row_records_the_client`: audit row field
- `test_the_access_list_can_admit_an_address_with_a_password`: access-list creation, covered by test_one_step_account_creation
- `test_the_access_list_without_a_password_still_creates_no_account`: access-list creation, covered by test_one_step_account_creation

`test_join_card_issuer_removed.py`

- `test_a_card_from_an_issuer_still_on_the_workshop_admits`: happy path

`test_jwt_compat.py`

- `test_pyjwt_mints_the_bytes_jose_minted`: byte equality of encodings
- `test_a_future_iat_is_still_accepted_as_jose_accepted_it`: clock-skew acceptance

`test_oidc_sign_in.py`

- `test_keys_are_cached_and_refetched_only_for_an_unknown_key`: key cache
- `test_a_malformed_token_is_refused`: malformed variants of test 6
- `test_a_tenant_named_by_domain_turns_microsoft_off_rather_than_guessing`: config edge
- `test_a_personal_microsoft_address_is_verified_and_only_lower_cased`: address case folding
- `test_microsoft_redemption_goes_to_the_configured_tenant`: tenant routing
- `test_redirect_uris`: redirect URI list

`test_oidc_sign_in_admission.py`

- `test_an_admitted_yahoo_address_gets_an_account_at_its_admitted_tier`: provider variant of test 1
- `test_a_google_account_keeps_its_provider_and_its_avatar`: avatar and provider display
- `test_an_unconfigured_provider_is_not_available`: config edge

`test_one_step_account_creation.py`

- `test_a_password_sent_without_a_mode_is_still_set`: mode variants
- `test_make_a_temporary_password_for_a_designer`: mode variants
- `test_provider_only_without_a_link`: mode variants
- `test_provider_only_with_a_link_when_mail_is_off`: mode variants
- `test_provider_only_with_a_link_is_sent_after_the_commit`: mode variants

`test_password_change_enforcement.py`

- `test_the_allow_list_is_exactly_what_the_change_password_screen_needs`: allow-list mechanics covered by tests 6 and 21
- `test_every_allow_listed_route_is_one_this_application_publishes`: allow-list mechanics covered by tests 6 and 21
- `test_the_method_is_part_of_the_entry`: allow-list mechanics covered by tests 6 and 21
- `test_a_root_path_does_not_lock_anybody_out_of_the_allow_list`: allow-list mechanics covered by tests 6 and 21
- `test_the_rest_of_the_allow_list_answers_a_flagged_account`: allow-list mechanics covered by tests 6 and 21
- `test_browsers_are_allowed_to_read_the_header`: header exposure covered by test 28
- `test_the_new_session_token_rides_in_a_header_a_browser_may_read`: header exposure covered by test 28
- `test_the_browser_can_read_the_header`: header exposure covered by test 28
- `test_a_refused_request_attributes_nothing_in_the_usage_stitch`: usage attribution
- `test_having_no_password_is_a_credential_too`: claim edge cases
- `test_a_token_from_before_the_binding_is_accepted_exactly_as_it_was`: claim edge cases
- `test_the_credential_claim_has_one_way_in`: claim edge cases
- `test_a_flagged_account_signs_in_and_reads_its_own_account`: happy path covered by test 6
- `test_the_dataset_api_refuses_a_flagged_admin_on_either_credential`: same rules as tests 9, 10 and 12
- `test_the_configured_master_admin_and_a_password_less_account_are_not_held`: same rules as tests 9, 10 and 12
- `test_a_google_session_lasts_while_the_password_does_not_change`: Google session lifetime

`test_password_checks_off_the_event_loop.py`

- `test_a_password_check_does_not_stall_other_requests`: event-loop placement, performance
- `test_another_network_keeps_its_own_password_budget`: budget per network

`test_password_hash_compat.py`

- `test_a_new_hash_has_the_format_and_cost_passlib_wrote`: hash format and cost
- `test_the_longest_checkable_password_still_hashes`: length edge cases
- `test_a_stored_hash_of_the_wrong_length_raises_as_it_did`: length edge cases

`test_password_link_issuer_standing.py`

- `test_a_link_from_an_issuer_in_good_standing_still_works`: happy path

`test_session_details_version_db.py`

- `test_a_stale_edit_whose_every_field_already_matches_is_applied`: no-op variant
- `test_a_guest_typed_answer_counts_once_and_the_review_lists_what_is_left`: guest answer count

`test_signin_role_contract.py`

- `test_the_module_speaks_the_contracts_copy`: copy
- `test_every_admin_screen_says_new_accounts_only`: copy
- `test_a_change_of_role_writes_one_audit_entry_and_an_echo_writes_none`: audit entry count

`test_signin_role_once.py`

- `test_a_new_account_on_the_designer_roster_is_created_as_a_designer`: variants of the same rule
- `test_the_master_admin_address_is_still_restored`: variants of the same rule
- `test_the_users_patch_is_the_door_that_audits_a_change_of_role`: variants of the same rule
- `test_adding_an_address_never_writes_an_account_and_says_when_it_keeps_its_role`: variants of the same rule
- `test_the_sanction_register_audits_its_raise_only_after_the_commit`: variants of the same rule

`test_suspension_revokes_sessions.py`

- `test_changing_somebodys_role_is_not_a_revocation`: variants of the same rule
- `test_barring_an_address_with_no_account_behind_it_is_quiet`: variants of the same rule
- `test_re_barring_an_already_rejected_row_still_ends_the_session`: variants of the same rule
- `test_the_patch_door_onto_the_same_decision_ends_it_too`: variants of the same rule
- `test_ending_a_professors_empanelment_does_not_sign_the_professor_out`: variants of the same rule

`test_two_factor.py`

- `test_anything_but_six_ascii_digits_is_not_an_authenticator_code`: code and secret formats
- `test_a_secret_is_160_bits_of_unpadded_base32`: code and secret formats
- `test_the_otpauth_uri_names_the_issuer_and_the_account`: code and secret formats
- `test_recovery_codes_are_ten_unambiguous_xxxx_xxxx_codes`: code and secret formats
- `test_a_recovery_code_is_read_however_it_was_typed`: code and secret formats
- `test_the_kind_of_code_is_decided_by_its_shape`: code and secret formats
- `test_the_qr_path_redraws_exactly_the_matrix_and_the_svg_has_the_shape_clients_parse`: code and secret formats
- `test_a_challenge_token_needs_its_purpose_its_key_and_its_time`: covered by test 15
- `test_an_account_without_two_step_verification_signs_in_as_before`: no-2FA path
- `test_an_unconfirmed_setup_is_off_signs_in_without_a_code_and_cancel_discards_it`: pending variants of test 22
- `test_a_setup_older_than_fifteen_minutes_is_cleared_and_cannot_be_confirmed`: pending variants of test 22
- `test_no_response_carries_the_secret_or_the_hashes`: covered by test 32
- `test_sign_in_says_too_many_attempts_only_when_every_way_in_is_locked`: messages and notification
- `test_the_owner_is_emailed_once_when_a_lock_is_written`: messages and notification
- `test_a_lapsed_lock_lets_the_right_code_in_and_resets_the_budget`: lockout timing variants
- `test_a_claim_outside_the_window_starts_a_new_one`: lockout timing variants
- `test_lockouts_escalate_once_per_lock`: lockout timing variants
- `test_the_lockout_count_decays_a_day_after_the_last_lock`: lockout timing variants
- `test_twenty_parallel_wrong_codes_over_http_check_at_most_the_budget`: same budget rule as test 40 over HTTP

`test_user_identity_cache.py`

- `test_an_authenticated_request_costs_one_query_cold_and_none_warm`: query counts, performance
- `test_a_burst_of_concurrent_cold_requests_costs_one_query_not_twenty`: query counts, performance
- `test_turning_the_cache_off_restores_a_query_per_request`: query counts, performance
- `test_the_cache_is_capped_and_evicts_the_least_recently_used_identity`: cache housekeeping
- `test_an_expired_entry_is_dropped_rather_than_left_to_accumulate`: cache housekeeping
- `test_no_future_outlives_the_request_that_created_it`: cache housekeeping

`test_users_endpoint_empanels.py`

- `test_a_designer_created_here_is_empanelled_before_they_have_signed_in`: happy path and no-op
- `test_creating_somebody_who_is_not_a_designer_empanels_nobody`: happy path and no-op

### Parametrize lists cut down

- `test_auth_identity_and_password_links.py::test_both_doors_give_one_answer_over_http`: 6 to 3 cases

### Kept

- `test_aadhaar_api.py`: KEEP 1: the Aadhaar flags default off and hide every route and column; KEEP 1: consent first, permitted columns only, tampered or foreign cards refused, withdrawal clears; KEEP 1: who may verify and who decides a mismatch; KEEP 1: audits and throttles carry no personal data; KEEP 1: online OTP verifies and throttles; 14 of 17 tests kept
- `test_aadhaar_fingerprint.py`: KEEP 3: the fingerprint formula is the cross-portal code byte for byte; KEEP 1: one fingerprint per number, only normalised numbers, nothing stored without the key; KEEP 2: sealing, retraction, re-sends and lookups by fingerprint; KEEP 1: every surface shows the mask, history and logs never the number; KEEP 2: the drop migration ships guarded; KEEP 1: the register stores a fingerprint and leaks nothing; 15 of 20 tests kept
- `test_aadhaar_kms_signing.py`: KEEP 1: KMS signatures verify and the boot check refuses a wrong key or certificate; 3 of 8 tests kept
- `test_aadhaar_log_retention.py`: KEEP 1: old Aadhaar logs are archived and deleted on schedule, never under five years; 2 of 4 tests kept
- `test_aadhaar_names.py`: KEEP 1: a name mismatch is decided by the same-person rule; 2 of 4 tests kept
- `test_aadhaar_offline.py`: KEEP 1: swapped certificates, tampered, unsigned, untrusted, wrapped and entity-laden documents are refused; KEEP 1: a genuine QR and offline zip verify and yield storable fields only; KEEP 1: non-QR input, wrong share codes, stale XML and odd zips are refused; 14 of 22 tests kept
- `test_aadhaar_offline_xml_bounded.py`: KEEP 1: an element flood is refused before signature work; 1 of 2 tests kept
- `test_aadhaar_online.py`: KEEP 1: requests are signed, tokens bind the caller, foreign answers are refused; KEEP 1: a right OTP authenticates and a wrong one is refused; KEEP 1: invalid numbers never leave the server; KEEP 1: online auth stays off with any credential missing; 7 of 16 tests kept
- `test_account_provisioning.py`: KEEP 1: each tier provisions only below itself and cannot grant capabilities or overturn bars; KEEP 2: one account per address in any case, races give 409; KEEP 1: nobody sets their own password here; a password set for another is temporary and ends sessions; KEEP 1: barred addresses, professors and higher tiers are out of reach; KEEP 1: link minting and revoking authority; KEEP 1: two password accounts on one mailbox are refused; KEEP 1: the script never echoes the password and refuses what the route refuses; KEEP 1: promotions withdraw lower links and approvals never change an account; KEEP 1: only the master admin owns every spelling of its mailbox; KEEP 2: no deletes by a manager, no 500 on races, no mailbox takeover; KEEP 1: a designer a ministry admin provisions is admitted and empanelled; 29 of 63 tests kept
- `test_account_security_review.py`: KEEP 1: forgot password has a process-wide cap; KEEP 1: a password change ends old tokens and a first password needs the second factor; KEEP 1: nobody changes their own address; a master admin cannot reset another; KEEP 1: unknown addresses answer and cost like real ones; one identifier is one key; KEEP 1: a new address alerts the old one; 9 of 19 tests kept
- `test_auth_identity_and_password_links.py`: KEEP 2: identifier normalisation matches the migration SQL; KEEP 1: tampered, expired, oversized and nonce-less tokens are refused; the digest is not the token; KEEP 1: a password change retires its tokens; KEEP 1: the account budget closes and spans every spelling; KEEP 1: who may issue and redeem a link; KEEP 1: approvals never write accounts; only admins move capability flags; KEEP 2: one password ceiling and passwords kept exactly as typed; KEEP 1: mailbox and bar rules for Google sign-in and moves; KEEP 1: tokens and credentials never reach the access log; KEEP 1: both token doors answer and rate-limit alike; 31 of 55 tests kept
- `test_auth_limitations.py`: KEEP 1: sealed values carry their key id, rotate and cannot be relabelled; KEEP 1: the API refuses to boot without the key it needs; KEEP 1: stale, foreign and future provider proofs are refused; KEEP 1: a fresh provider proof sets the first password; KEEP 1: two-step and lock rules hold on the first-password door; 15 of 33 tests kept
- `test_change_password_budget.py`: KEEP 1: a stolen session cannot guess the current password; one shared budget; KEEP 1: the temporary password cannot be chosen again; 3 of 5 tests kept
- `test_forgot_password_and_account_help.py`: KEEP 1: no enumeration, no host-header links, no mail to barred accounts, silent cap; KEEP 1: provider-only accounts need a fresh provider sign-in; KEEP 1: sign-out everywhere and who may use it; 8 of 13 tests kept
- `test_join_card_issuer_removed.py`: KEEP 1: a removed issuer's card admits nobody; 2 of 3 tests kept
- `test_jwt_compat.py`: KEEP 1: existing tokens decode; what was refused stays refused; expiry holds; 3 of 5 tests kept
- `test_oidc_sign_in.py`: KEEP 1: genuine Microsoft and Yahoo tokens are accepted; KEEP 1: keys, algorithms, payloads, audiences, issuers and tenants are enforced; KEEP 1: expiry, future tokens and nonces; KEEP 1: only verified addresses; KEEP 1: code redemption, no logged credential, unconfigured providers, one credential per body; 21 of 27 tests kept
- `test_oidc_sign_in_admission.py`: KEEP 1: only admitted, verified, unsuspended addresses get accounts; KEEP 1: existing accounts keep their grants; no mailbox folding; forged tokens say nothing; 7 of 10 tests kept
- `test_one_step_account_creation.py`: KEEP 5: create an account with a password; KEEP 3: the mode must be chosen and consistent; KEEP 2: a failure writes nothing; KEEP 1: only below your tier, only master makes an admin; duplicates named; 6 of 11 tests kept
- `test_password_change_enforcement.py`: KEEP 1: a flagged account reaches the change screen and nothing else; KEEP 1: who is held, including on the dataset API; KEEP 1: tokens are bound to the password and claims cannot be forged; KEEP 1: a change releases the account, ends other sessions and hands a readable token; KEEP 1: racing sign-ins and dataset tokens are retired; 15 of 31 tests kept
- `test_password_checks_off_the_event_loop.py`: KEEP 1: rotating the identifier does not buy unlimited checks; 1 of 3 tests kept
- `test_password_hash_compat.py`: KEEP 2: stored hashes still verify; refused inputs stay refused; malformed hashes raise; 3 of 6 tests kept
- `test_password_link_issuer_standing.py`: KEEP 1: a suspended or deleted issuer's link is refused; 2 of 3 tests kept
- `test_roster_bar_ends_sessions_when_the_sweep_is_cut.py`: KEEP 6: a bar ends the account's sessions even when the sweep is cut; 1 of 1 tests kept
- `test_session_details_version_db.py`: KEEP 2: stale edits are refused per field and unrelated writes do not block; 4 of 6 tests kept
- `test_signin_role_contract.py`: KEEP 3: the shared sign-in role vectors; KEEP 3: the sibling portal carries the same rule; 4 of 7 tests kept
- `test_signin_role_once.py`: KEEP 1: sign-in never writes a role from the list; 4 of 9 tests kept
- `test_suspension_revokes_sessions.py`: KEEP 1: suspension, rejection and an ended empanelment end exactly that session; 4 of 9 tests kept
- `test_two_factor.py`: KEEP 1: RFC vectors, the window, encrypted secrets; KEEP 1: challenges, replay and recovery codes; KEEP 1: provider sign-ins are challenged; KEEP 1: setup, pending, cancel and disable; KEEP 1: who may reset, and a reset ends sessions and clears locks; KEEP 1: lockouts and guess budgets; KEEP 1: no serializer carries a secret; KEEP 1: dataset tokens need the second factor; 28 of 47 tests kept
- `test_user_identity_cache.py`: KEEP 1: demotions, deletions and revocations reach the cache; the token role never authorises; KEEP 1: every user-row writer invalidates the cache; 7 of 13 tests kept
- `test_users_endpoint_empanels.py`: KEEP 1: an ended empanelment is never revived; it is keyed by the mailbox; 2 of 4 tests kept

## Permissions, role ladder, access gate, rosters and privacy

26 files and 415 tests before; 24 files and 170 tests after.

### Deleted files

- `test_client_refusals.py`: log-reader ops tooling, no user-facing behaviour (5 tests)
- `test_user_deletion_counts_degrade.py`: refusal message wording (8 tests)

### Deleted tests

`test_access_roster.py`

- `test_a_single_status_value_behaves_exactly_as_it_did_before_status_became_plural`: list filter plumbing
- `test_status_accepts_both_the_repeated_and_comma_joined_spelling_for_multiple_values`: list filter plumbing
- `test_default_query_includes_every_status_and_every_role_by_absence`: list filter plumbing
- `test_role_match_truncated_is_always_false_on_this_route`: list filter plumbing
- `test_roles_filter_with_the_reserved_default_token`: list filter plumbing
- `test_all_named_roles_ticked_excludes_the_reserved_default_row_unlike_absence`: list filter plumbing
- `test_each_date_field_filters_on_its_own_column`: list filter plumbing
- `test_an_out_of_range_date_field_is_a_422_naming_the_valid_five`: sort and query validation of an admin list
- `test_sort_by_email_orders_the_page_and_defaults_to_ascending`: sort and query validation of an admin list
- `test_an_unknown_sort_token_is_a_422_naming_the_real_ones`: sort and query validation of an admin list
- `test_an_unknown_dir_token_is_a_422`: sort and query validation of an admin list

`test_admin_serve_as.py`

- `test_a_clean_appointment_breaks_no_rule`: validator unit variants covered by tests 49 to 52
- `test_nobody_appoints_themselves_to_any_post`: validator unit variants covered by tests 49 to 52
- `test_one_person_is_never_both_directors`: validator unit variants covered by tests 49 to 52
- `test_an_inspector_never_supervises_and_a_supervisor_never_inspects`: validator unit variants covered by tests 49 to 52
- `test_an_author_never_inspects_or_supervises`: validator unit variants covered by tests 49 to 52
- `test_authorship_is_no_bar_to_being_a_designer`: validator unit variants covered by tests 49 to 52
- `test_a_post_holder_is_refused_designer_access`: validator unit variants covered by tests 49 to 52
- `test_every_broken_rule_is_named_and_none_is_swallowed_by_another`: validator unit variants covered by tests 49 to 52
- `test_the_write_refusal_names_every_post_in_one_order`: validator unit variants covered by tests 49 to 52
- `test_an_account_problem_is_a_422_and_a_staffing_problem_alone_is_a_409`: validator unit variants covered by tests 49 to 52
- `test_only_a_role_that_may_hold_a_post_pays_for_the_write_gates_query`: validator unit variants covered by tests 49 to 52
- `test_the_inspector_tier_and_every_administrator_tier_may_be_appointed_to_inspect`: validator unit variants covered by tests 49 to 52
- `test_the_inspector_validator_applies_every_separation_rule_as_a_409`: validator unit variants covered by tests 49 to 52
- `test_the_workshops_inspector_or_supervisor_is_refused_a_viewer_row_on_it`: gate internals covered by the door tests
- `test_without_a_workshop_the_grant_rule_asks_nothing_about_posts`: gate internals covered by the door tests
- `test_a_role_refusal_and_a_post_refusal_arrive_together_as_one_422`: gate internals covered by the door tests
- `test_the_write_gate_refuses_a_holder_by_post_and_asks_nothing_of_a_designer`: gate internals covered by the door tests
- `test_the_artisan_import_asks_the_write_gate_before_it_reads_the_workbook`: gate internals covered by the door tests
- `test_the_doors_a_holder_keeps_do_not_ask_the_write_gate`: gate internals covered by the door tests
- `test_a_holder_decides_no_access_request_on_their_workshop_either_way`: gate internals covered by the door tests
- `test_a_holder_prints_no_join_card_for_their_workshop`: gate internals covered by the door tests
- `test_every_route_that_writes_the_team_or_unfiles_an_artisan_asks_the_write_gate_first`: route sweeps over source, covered by the door tests
- `test_every_record_form_passes_the_workshop_its_row_is_filed_under`: route sweeps over source, covered by the door tests
- `test_every_other_write_to_a_filed_record_asks_about_the_workshop_it_is_filed_under`: route sweeps over source, covered by the door tests
- `test_every_edit_of_a_questionnaire_form_asks_about_the_workshop_it_is_attached_to`: route sweeps over source, covered by the door tests
- `test_every_media_door_asks_about_the_files_workshops_before_it_writes`: route sweeps over source, covered by the door tests
- `test_the_write_loader_spares_a_holder_only_where_the_caller_says_so`: loader and directory internals
- `test_the_designer_directories_leave_the_caller_out_only_for_a_workshop_that_exists`: loader and directory internals
- `test_the_directory_queries_leave_the_caller_out_inside_the_where`: loader and directory internals
- `test_a_record_form_refuses_a_holder_taking_a_record_out_of_their_workshop`: record-form variants of tests 66 and 68
- `test_a_holder_changes_nothing_on_a_record_filed_under_their_workshop`: record-form variants of tests 66 and 68
- `test_off_their_workshop_a_holders_record_forms_are_answered_exactly_as_before`: record-form variants of tests 66 and 68
- `test_everybody_else_takes_a_record_out_and_a_designer_is_asked_nothing`: record-form variants of tests 66 and 68
- `test_the_record_a_file_hangs_off_is_read_through_every_spelling_and_one_hop`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_a_holder_changes_no_file_of_their_workshop_and_everybody_else_is_answered_as_before`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_the_upload_the_job_retry_and_the_review_edit_ask_before_they_write`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_an_upload_is_read_as_the_row_it_would_become`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_the_ladder_reads_no_row_a_design_workshop_claims`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_the_unfiled_doors_ask_about_the_design_workshop_before_they_write`: file and unfiled-door internals covered by tests 71, 74 and 79
- `test_nobody_takes_themselves_off_a_post_and_the_sentence_says_who_can`: same rule as test 81
- `test_every_administrator_tier_serves_in_every_supervisory_post`: allowed paths
- `test_every_administrator_tier_is_named_a_designer_and_then_writes`: allowed paths
- `test_opening_a_workshop_is_not_authoring_it`: allowed paths
- `test_the_three_tiers_serve_exactly_as_they_did`: allowed paths
- `test_an_administrator_holding_no_post_sees_two_empty_lists_and_a_designer_is_refused`: allowed paths
- `test_a_post_holder_keeps_reading_appointing_others_restoring_and_reporting`: allowed paths
- `test_the_refusal_is_the_post_so_everybody_else_and_the_holder_off_it_still_refile`: allowed paths
- `test_the_pickers_offer_the_administrator_tiers_and_never_the_person_appointing`: picker contents
- `test_the_designer_pickers_leave_the_reader_out_only_for_a_workshop_that_exists`: picker contents
- `test_the_ministry_dashboard_counts_a_creator_only_where_they_wrote_the_workshop`: dashboard count
- `test_the_unfiled_report_lists_no_row_a_design_workshop_claims`: list display and bulk-map message
- `test_a_holders_bulk_map_leaves_their_workshops_rows_alone_and_says_so`: list display and bulk-map message
- `test_the_batched_holder_question_answers_exactly_what_the_file_by_file_one_does`: internal equivalence of two queries

`test_anonymous_route_sweep.py`

- `test_the_allowlist_names_only_routes_that_exist`: meta check on the allow-list
- `test_the_allowlisted_endpoints_answer_anonymously`: allowed path

`test_data_access_scope.py`

- `test_a_revoke_and_a_reinstate_do_not_touch_the_scope`: no-op variants
- `test_a_repeated_record_is_stored_once`: no-op variants

`test_directorate_tiers.py`

- `test_the_three_tiers_sit_at_42_45_and_48_strictly_between_professor_and_admin`: rank numbers and labels
- `test_every_rank_on_the_ladder_is_distinct_and_that_is_not_a_style_preference`: rank numbers and labels
- `test_each_directorate_label_is_the_job_title_and_nothing_else`: rank numbers and labels
- `test_the_edit_reach_equals_the_review_reach_which_is_where_these_tiers_differ_from_an_inspector`: allowed paths
- `test_every_professor_floor_in_deps_opens_for_all_three_and_the_inheritance_is_intended`: allowed paths
- `test_a_directorate_tier_reads_an_unmasked_aadhaar_number_and_that_is_deliberate`: allowed paths
- `test_a_directorate_tiers_own_fieldwork_enters_the_archive_approved`: allowed paths
- `test_a_directorate_tier_takes_every_row_out_and_reading_was_never_the_gate`: allowed paths
- `test_a_directorate_tier_resolves_every_uploaders_media_and_both_call_sites_matter`: allowed paths
- `test_the_documentation_frozensets_still_agree_with_the_predicates_that_ignore_them`: documentation and predicate meta checks
- `test_the_provisioner_set_is_what_its_predicate_reads`: documentation and predicate meta checks
- `test_exactly_three_tiers_provision_accounts`: covered by tests 12 and 20

`test_identity_masking.py`

- `test_the_registry_masks_both_identity_numbers`: same as test 2
- `test_an_artisan_with_no_card_shows_no_card_row`: empty-card display
- `test_the_card_number_validator_would_have_accepted_its_own_mask`: internals covered by test 8
- `test_the_update_schema_hands_a_masked_number_on_untouched`: internals covered by test 8
- `test_the_response_shows_that_editor_masks_in_the_first_place`: internals covered by test 8

`test_inspector_tier.py`

- `test_the_tier_exists_at_37_strictly_between_designer_and_professor`: rank and label
- `test_the_label_says_reviewer_too_and_the_stored_token_does_not`: rank and label
- `test_an_inspector_may_review_a_designers_records`: allowed paths
- `test_an_inspector_reviews_every_tier_beneath_it`: allowed paths
- `test_the_tiers_above_an_inspector_still_review_it`: allowed paths
- `test_an_inspector_may_open_the_review_queue`: allowed paths
- `test_an_inspector_may_create_records_because_the_ladder_is_inclusive`: allowed paths

`test_master_admin_peers.py`

- `test_minting_a_peer_and_managing_a_lower_tier_both_still_work`: allowed path

`test_permission_matrix.py`

- `test_a_professor_still_creates_a_craft`: allowed paths
- `test_a_ministry_admin_opens_a_workshop`: allowed paths
- `test_a_researcher_or_designer_opens_all_four_record_types`: allowed paths
- `test_a_researcher_or_designer_opens_the_fifth_record_type_an_interview`: allowed paths
- `test_a_volunteer_still_attaches_media_to_an_existing_record`: allowed paths
- `test_a_volunteer_still_answers_an_interview_that_already_exists`: allowed paths
- `test_a_volunteer_still_comments_on_an_existing_record`: allowed paths
- `test_the_pause_holds_a_clip_that_is_not_a_media_row`: allowed paths
- `test_an_admin_still_transcribes_a_clip_that_is_not_a_media_row`: allowed paths
- `test_a_typed_craft_name_never_mints_a_craft`: covered by test_craft_catalogue_api
- `test_a_professor_edits_the_work_of_everyone_ranked_below_them`: predicate restatements
- `test_the_edit_ladder_is_the_review_ladder_and_not_a_second_reading_of_it`: predicate restatements
- `test_the_craft_and_workshop_predicates_read_rank_alone`: predicate restatements
- `test_the_designer_set_reaches_the_workshop_write`: allowed paths
- `test_whoever_may_hold_an_inspection_reaches_the_two_write_doors`: allowed paths
- `test_the_content_admin_set_is_the_three_admin_tiers`: allowed paths
- `test_every_content_admin_deletes`: allowed paths
- `test_the_forms_author_deletes_restores_and_removes_its_questions`: allowed paths
- `test_a_content_admin_deletes_somebody_elses_form`: allowed paths
- `test_the_forms_author_edits_it`: allowed paths
- `test_a_content_admin_edits_somebody_elses_form`: allowed paths
- `test_the_forms_author_reuploads_its_workbook`: allowed paths
- `test_a_content_admin_reuploads_somebody_elses_workbook`: allowed paths
- `test_a_content_admin_publishes_a_form_to_everyone`: allowed paths
- `test_the_author_edits_their_own_comment`: allowed paths

`test_platform_access_gate.py`

- `test_the_grandfathered_row_carries_the_real_joining_date`: joining date display
- `test_pending_and_wrong_password_are_different_answers`: refusal wording and labels
- `test_a_rejected_person_is_told_they_were_rejected`: refusal wording and labels
- `test_a_barred_account_is_told_its_access_was_suspended`: refusal wording and labels
- `test_every_refusal_is_labelled_for_the_two_sign_in_screens`: refusal wording and labels
- `test_the_label_is_readable_by_a_browser_on_the_other_origin`: refusal wording and labels
- `test_a_suspended_empanelment_still_answers_in_the_empanelments_words`: refusal wording and labels
- `test_a_master_admin_is_not_gated_on_the_google_path_either`: master admin variants of test 10
- `test_a_master_admin_with_a_suspended_row_still_signs_in`: master admin variants of test 10
- `test_an_empanelled_designer_with_no_account_is_still_provisioned`: empanelment side effects
- `test_empanelling_somebody_who_is_waiting_answers_their_request`: empanelment side effects
- `test_an_allow_listed_designer_with_no_empanelment_is_empanelled_on_the_spot`: empanelment side effects
- `test_the_queue_is_a_filter_over_the_one_list`: list filter
- `test_suspending_an_entry_keeps_the_record`: record keeping display
- `test_restoring_keeps_the_original_joining_date`: record keeping display
- `test_an_account_an_admin_creates_can_sign_in_immediately`: allowed paths
- `test_correcting_an_address_does_not_lock_the_account_out`: allowed paths
- `test_an_admitted_admin_still_gets_a_dataset_token`: allowed paths
- `test_a_master_admin_with_a_suspended_row_still_mints`: allowed paths

`test_privacy_withholding.py`

- `test_redaction_keeps_every_copy_for_the_uploader`: allowed paths
- `test_session_reads_keep_the_uploaders_own_transcript`: allowed paths
- `test_report_sheets_keep_pehchan_for_a_professor`: allowed paths

`test_process_step_authorization.py`

- `test_removing_the_guard_brings_the_hole_straight_back`: mutation self-check
- `test_a_stranger_may_still_fill_an_empty_field_while_resending_the_step_list_untouched`: allowed paths
- `test_a_stranger_may_append_a_step_because_a_step_that_does_not_exist_is_an_empty_field`: allowed paths
- `test_the_owner_may_still_delete_their_own_steps`: allowed paths
- `test_an_admin_may_still_rewrite_anybody_s_steps`: allowed paths
- `test_a_save_that_leaves_the_steps_alone_writes_no_step_revision`: no-op path

`test_record_edit_access.py`

- `test_an_untouched_artisan_save_by_a_contributor_is_not_refused`: no-op paths
- `test_a_status_the_contributor_cannot_set_is_left_to_the_status_policy`: no-op paths
- `test_attaching_photos_with_their_exif_needs_no_change_to_a_filled_field`: covered by test 7
- `test_the_owner_changes_a_filled_field`: allowed paths
- `test_an_admin_changes_a_filled_field`: allowed paths
- `test_a_data_access_edit_grant_changes_a_filled_field`: allowed paths
- `test_a_repost_of_the_same_location_is_not_a_change`: location repost no-ops
- `test_a_reposted_location_keeps_the_stored_one`: location repost no-ops
- `test_a_workshop_response_names_the_viewers_edit_level`: response field display
- `test_a_craft_response_names_the_viewers_edit_level`: response field display

`test_record_media_urls.py`

- `test_dropping_the_viewer_again_brings_the_defect_straight_back`: mutation self-check
- `test_the_product_detail_carries_it_too`: the same URL rule on other surfaces
- `test_saving_a_product_does_not_take_the_url_off_the_response`: the same URL rule on other surfaces
- `test_the_tools_list_carries_a_fetchable_url_for_the_uploaders_own_photograph`: the same URL rule on other surfaces
- `test_the_tool_detail_carries_it_too`: the same URL rule on other surfaces
- `test_the_process_detail_carries_urls_for_the_process_AND_its_steps`: the same URL rule on other surfaces
- `test_an_admin_is_handed_the_url_as_well`: the same URL rule on other surfaces

`test_review_edit_authority.py`

- `test_the_same_reviewer_keeps_every_action_that_is_not_a_rewrite`: allowed path
- `test_a_professor_fixes_a_researchers_record_and_leaves_the_audit_trail`: allowed path with audit detail
- `test_a_role_that_holds_no_post_is_answered_without_asking`: internal short-cut

`test_revision_pii_redaction.py`

- `test_a_silent_contact_edit_is_impossible`: ledger shape and wording details
- `test_the_direction_of_the_change_is_legible`: ledger shape and wording details
- `test_re_clearing_an_already_empty_column_does_not_claim_a_retraction`: ledger shape and wording details
- `test_the_entry_is_marked_redacted_so_a_reader_can_tell`: ledger shape and wording details
- `test_an_ordinary_field_still_records_its_real_values`: ledger shape and wording details
- `test_one_payload_redacts_only_the_redacted_half`: ledger shape and wording details
- `test_nothing_meaningful_changed_still_writes_no_row`: ledger shape and wording details
- `test_the_two_sets_do_not_overlap`: ledger shape and wording details
- `test_the_redacted_set_is_the_five_columns_the_comment_argues_for`: ledger shape and wording details
- `test_a_redacted_entry_reaches_the_reader_with_its_shape_intact`: ledger shape and wording details
- `test_the_contact_columns_were_never_affected_and_still_are_not`: ledger shape and wording details
- `test_an_ordinary_column_in_the_same_blob_still_carries_its_values`: ledger shape and wording details
- `test_a_historical_replacement_row_does_not_read_as_nothing_having_changed`: ledger shape and wording details
- `test_every_redacted_change_wording_is_in_the_closed_pair_set`: ledger shape and wording details
- `test_a_genuine_placeholder_is_returned_byte_for_byte`: ledger shape and wording details
- `test_a_provenance_stamp_under_an_identity_key_still_names_its_editor`: ledger shape and wording details
- `test_a_plain_artisan_row_is_masked_exactly_as_before`: ledger shape and wording details

`test_role_ladder_parity.py`

- `test_the_web_provisioner_set_is_the_servers`: client UI gating subsets
- `test_the_content_admin_set_is_the_servers_on_both_clients`: client UI gating subsets
- `test_the_web_approving_authority_is_the_servers`: client UI gating subsets
- `test_the_web_post_holder_sets_are_the_servers`: client UI gating subsets
- `test_the_self_enforcing_claim_is_true_of_the_source`: source sweeps and parser self-checks
- `test_every_mirror_row_is_well_formed`: source sweeps and parser self-checks
- `test_the_rank_reader_does_not_read_prose_as_a_rank_entry`: source sweeps and parser self-checks
- `test_no_unregistered_file_enumerates_the_ladder`: source sweeps and parser self-checks
- `test_the_sweep_actually_reaches_both_client_trees`: source sweeps and parser self-checks

`test_roster_and_version_live.py`

- `test_the_access_roster_names_who_added_and_who_decided`: roster display
- `test_the_designer_roster_names_who_empanelled`: roster display
- `test_a_sign_in_moves_the_last_time_and_keeps_the_first`: roster display

`test_roster_filters.py`

- `test_standing_and_activeOnly_disagreement_is_a_422`: admin list filter and validation plumbing
- `test_standing_and_activeOnly_agreement_is_not_refused`: admin list filter and validation plumbing
- `test_an_unknown_standing_value_is_a_422_naming_the_two_real_values`: admin list filter and validation plumbing
- `test_activeOnly_true_still_means_standing_active_for_a_client_that_never_changed`: admin list filter and validation plumbing
- `test_default_designer_roster_lists_suspended`: admin list filter and validation plumbing
- `test_absent_roles_returns_every_tier_including_never_signed_in`: admin list filter and validation plumbing
- `test_roles_filter_matches_by_the_linked_accounts_role_not_a_roster_column`: admin list filter and validation plumbing
- `test_roles_never_signed_in_reserved_token_matches_firstSeenAt_null`: admin list filter and validation plumbing
- `test_an_unknown_roles_value_is_a_422`: admin list filter and validation plumbing
- `test_role_match_truncation_is_reported_on_the_wire_and_logged_at_error`: admin list filter and validation plumbing
- `test_role_match_at_exactly_the_cap_is_not_truncated_and_still_finds_the_row`: admin list filter and validation plumbing
- `test_roleMatchTruncated_is_false_when_no_role_filter_was_requested`: admin list filter and validation plumbing
- `test_institution_filter_is_an_exact_match_across_both_standings`: admin list filter and validation plumbing
- `test_institutions_reserved_none_token_matches_null_but_not_empty_string`: admin list filter and validation plumbing
- `test_institutions_endpoint_excludes_null_and_empty_institutions`: admin list filter and validation plumbing
- `test_institutions_endpoint_states_truncation_past_its_cap`: admin list filter and validation plumbing
- `test_an_unknown_sort_value_is_a_422`: admin list filter and validation plumbing
- `test_an_unknown_dir_value_is_a_422`: admin list filter and validation plumbing
- `test_dateField_firstSeen_range_excludes_the_never_signed_in_row`: admin list filter and validation plumbing
- `test_an_unknown_dateField_value_is_a_422`: admin list filter and validation plumbing

`test_roster_rewrite_atomic.py`

- `test_saving_the_same_roster_twice_running_is_not_a_conflict`: no-op path
- `test_neither_roster_helper_can_write_through_the_module_client`: structural check of helper wiring

`test_task_authority.py`

- `test_any_content_admin_withdraws_another_admins_task`: allowed paths
- `test_the_creator_can_still_delete_their_own_task`: allowed paths
- `test_the_master_admin_can_still_delete_anybodys_task`: allowed paths
- `test_the_assignee_can_still_report_progress`: allowed paths
- `test_the_master_admin_can_still_delete_a_batch`: allowed paths

`test_user_deletion.py`

- `test_deleting_an_account_that_created_nothing_still_works`: happy path

`test_viewer_grant_role_gate.py`

- `test_the_same_account_is_admitted_again_the_moment_the_role_comes_back`: allowed paths
- `test_a_designer_grantee_still_reaches_the_edit_door`: allowed paths
- `test_the_creator_and_the_admin_arms_are_untouched`: allowed paths
- `test_inspector_is_outside_the_workshop_role_set_by_construction`: allowed paths
- `test_an_inspector_reaches_the_workshop_through_their_own_loader`: allowed paths
- `test_an_admin_with_no_post_on_the_workshop_still_writes_it`: allowed paths
- `test_a_designers_save_pays_no_query_for_the_post_check`: query cost
- `test_the_viewer_picker_offers_every_role_the_viewer_write_accepts`: picker contents
- `test_the_designer_directory_offers_every_role_the_viewer_write_accepts`: picker contents

### Kept

- `test_access_roster.py`: KEEP 5: paging never repeats or skips a row; 1 of 12 tests kept
- `test_admin_serve_as.py`: KEEP 1: is_admin is exactly the two platform tiers; KEEP 1: who may be appointed to inspect; nobody grants themselves designer access; KEEP 1: questionnaire patches, refused creates and file ownership for post holders; KEEP 1: the separation rules for appointments; KEEP 1: a post holder is refused designer access, writes, imports and team changes; KEEP 1: a post holder writes no record, sitting, tool link or file of the workshop by any door; KEEP 1: the unfiled report respects design workshop claims and post holders; 28 of 81 tests kept
- `test_anonymous_route_sweep.py`: KEEP 1: no route outside the allow-list answers a stranger; 1 of 3 tests kept
- `test_data_access_scope.py`: KEEP 2: scope rows change exactly as asked and only when asked; 3 of 5 tests kept
- `test_directorate_tiers.py`: KEEP 1: each tier reviews strictly below itself; KEEP 1: no admin by name, no design workshop authority, no export; KEEP 1: minting, deleting, roster suspension and provisioning stay within reach; 9 of 21 tests kept
- `test_identity_masking.py`: KEEP 1: no surface prints a full identity number; KEEP 2: masked numbers never overwrite real ones and real ones still save; 5 of 10 tests kept
- `test_inspector_tier.py`: KEEP 1: an inspector reviews only below, rewrites nothing and holds no higher gate; 5 of 12 tests kept
- `test_master_admin_peers.py`: KEEP 1: a master admin cannot demote or delete a peer; 2 of 3 tests kept
- `test_permission_matrix.py`: KEEP 1: who may create, update and open records, crafts and workshops; KEEP 1: admins create, update and delete; KEEP 1: only admins hand a recording to the paid provider; KEEP 1: the edit ladder; KEEP 1: workshop writes and correction suggestions; KEEP 1: the matrix covers every tier; KEEP 1: deletes, form edits, reuploads, publishing and comments; 21 of 46 tests kept
- `test_platform_access_gate.py`: KEEP 2: every existing role still signs in after the migration; KEEP 1: pending refusals leak nothing and only the address is stored; KEEP 1: the master admin is never locked out; KEEP 1: unknown, rejected, hammering and capped requests; KEEP 1: the queue and approvals; KEEP 1: dataset tokens need an admitted admin without a temporary password; KEEP 1: the allow-list never revives an empanelment or rosters other roles; 20 of 39 tests kept
- `test_privacy_withholding.py`: KEEP 1: withheld transcripts stay out of every surface; KEEP 1: identity lookups stop after a day of misses; KEEP 1: report sheets mask identity numbers below professor; KEEP 1: Aadhaar verification withdrawals, holds and consent subjects; 16 of 19 tests kept
- `test_process_step_authorization.py`: KEEP 1: a stranger cannot empty, delete or rename steps; KEEP 2: deletions are recorded and a refusal leaves nothing half saved; 5 of 11 tests kept
- `test_record_edit_access.py`: KEEP 1: contributors fill blanks and add, never change, clear or remove; KEEP 6: the production save that was wrongly refused; KEEP 2: photo EXIF lists and appended notes keep what is stored; KEEP 1: workshop edit access changes a filled field and is recorded; 14 of 24 tests kept
- `test_record_media_urls.py`: KEEP 6: the uploader's own photograph carries a URL; KEEP 1: grantees see URLs; nobody else gets a URL or an object key; 4 of 11 tests kept
- `test_review_edit_authority.py`: KEEP 1: only those who may edit others' work rewrite from review, never a peer or a masked number; KEEP 1: workshop post holders rewrite, file and caption nothing from the queue; 7 of 10 tests kept
- `test_revision_pii_redaction.py`: KEEP 1: identity values never reach the history, which still records who and when; KEEP 1: old rows, smuggled blobs, forged placeholders and unknown keys show no digits; 9 of 26 tests kept
- `test_role_ladder_parity.py`: KEEP 3: every client mirror carries the server's tiers and ranks; 2 of 11 tests kept
- `test_roster_and_version_live.py`: KEEP 2: a version is claimed once; 1 of 4 tests kept
- `test_roster_filters.py`: KEEP 1: only admins read the institutions list; KEEP 5: paging never repeats or skips a row; 2 of 22 tests kept
- `test_roster_rewrite_atomic.py`: KEEP 2: a failed roster rewrite rolls back; a good one replaces wholesale; 4 of 6 tests kept
- `test_task_authority.py`: KEEP 1: only content admins delete; strangers cannot reassign or cancel; 3 of 8 tests kept
- `test_task_authority_after_demotion.py`: KEEP 1: a demoted creator loses authority over its tasks; 1 of 1 tests kept
- `test_user_deletion.py`: KEEP 2: removing someone with work is refused and says why; 1 of 2 tests kept
- `test_viewer_grant_role_gate.py`: KEEP 1: grants lapse with the role; post holders and inspectors cannot write; demoted viewers print nothing; 6 of 15 tests kept

## Platform: rate limits, proxies, idempotency, bounds, exports, request contract

49 files and 368 tests before; 34 files and 126 tests after.

### Deleted files

- `test_access_log_redaction_live_server.py`: the access-log filter and its installation are covered by test_auth_identity_and_password_links (1 tests)
- `test_android_version_follows_publish.py`: release numbering read from files, no runtime behaviour (2 tests)
- `test_async_plugin_order.py`: pytest plugin behaviour, enforced by conftest (3 tests)
- `test_audio_runtime_deps.py`: library import check, exercised by every audio test (1 tests)
- `test_box_interpreter_pin.py`: source-text checks of deploy scripts (8 tests)
- `test_craft_picker_path.py`: category path display (3 tests)
- `test_create_many_tiebreak.py`: display ordering of rows (3 tests)
- `test_email_db.py`: mail preference plumbing, not a guarded journey (1 tests)
- `test_generate_prisma_client.py`: build tooling that fails loudly on its own (5 tests)
- `test_import_footprint.py`: start-up import footprint, performance (4 tests)
- `test_insights_lane.py`: translation queue scheduling, retried on its own (6 tests)
- `test_nginx_response_times.py`: source-text checks of the deploy script (2 tests)
- `test_query_counts_db.py`: statement counts, performance (15 tests)
- `test_registry_version_memo.py`: memo internals; the schema tag tests cover the version moving (8 tests)
- `test_s3_client_reuse.py`: client reuse, performance (3 tests)

### Deleted tests

`test_android_location_compat.py`

- `test_the_web_shape_is_unaffected`: web shape unchanged, covered across the suite
- `test_lift_leaves_the_metadata_in_place`: lift helper internals
- `test_an_explicit_column_beats_the_metadata`: lift helper internals
- `test_lift_is_a_no_op_without_metadata`: lift helper internals

`test_app_release_version_code.py`

- `test_the_name_no_longer_derives_a_code`: removed derivation
- `test_the_download_name_carries_the_reset_version`: download file name

`test_app_url_guard.py`

- `test_production_boots_on_a_public_https_app_url`: boot happy paths and wiring
- `test_development_keeps_the_localhost_default`: boot happy paths and wiring
- `test_create_app_runs_the_guard`: boot happy paths and wiring
- `test_the_release_pins_production_and_a_public_app_url`: source-text check of the release

`test_app_version_cardinality.py`

- `test_an_implausible_version_code_is_not_recorded`: variants of the same bound
- `test_detached_writes_are_capped_when_the_database_is_slow`: variants of the same bound

`test_code_scanning_hardening.py`

- `test_good_proxy_entries_log_nothing`: no-op path
- `test_the_account_audit_line_names_only_the_password_mode`: log line field choice
- `test_two_factor_logs_read_only_the_user_id`: log line field choice
- `test_transcript_docx_text_drops_control_characters`: same sanitising as test 6 for documents

`test_conftest_database_gate.py`

- `test_the_gap_this_closes_is_real_and_not_merely_agreed_with_by_the_environment`: meta check
- `test_only_the_host_decides_and_an_unparseable_dsn_is_remote`: DSN parsing variants
- `test_needs_db_is_a_skip_marker_that_agrees_with_the_resolved_gate`: DSN parsing variants

`test_cross_portal_shared_modules.py`

- `test_the_shared_module_names_no_portal_specific_module`: import hygiene

`test_csv_formula_neutralisation.py`

- `test_the_cell_rule`: cell helper covered by the export tests

`test_export_text_encoding.py`

- `test_the_dataset_manifest_names_its_charset_and_sends_bengali_as_itself`: manifest charset detail

`test_forwarded_client_trust.py`

- `test_a_garbage_entry_stops_the_walk_at_the_last_address_a_proxy_wrote`: chain-walk variants
- `test_a_short_chain_is_the_address_our_proxy_saw`: chain-walk variants
- `test_a_trusted_inner_hop_is_walked_past_without_the_origin_secret`: chain-walk variants

`test_idempotency_key.py`

- `test_without_the_header_every_post_runs_as_before`: no-header path
- `test_malformed_keys_and_anonymous_callers`: malformed key variants
- `test_a_running_key_younger_than_fifteen_minutes_is_not_taken_over`: timing and allow-list constants
- `test_routes_off_the_create_allow_list_are_never_stored`: timing and allow-list constants
- `test_keys_are_kept_thirty_days`: timing and allow-list constants
- `test_a_reused_key_says_so_in_a_code_the_client_can_read`: error code wording
- `test_the_lookup_route_is_mounted`: route mount check

`test_idempotency_revoked_replay.py`

- `test_a_live_session_still_gets_the_stored_answer`: allowed path

`test_interview_version.py`

- `test_no_precondition_claims_nothing`: no-op paths
- `test_resending_identical_answers_leaves_the_version_alone`: no-op paths
- `test_a_version_half_a_second_off_is_refused_although_the_assert_would_pass_it`: timestamp precision internals
- `test_the_claim_compares_to_the_millisecond_the_column_stores`: timestamp precision internals
- `test_a_row_without_a_stored_version_is_not_claimed`: timestamp precision internals

`test_naming.py`

- `test_the_golden_table_holds_the_design_rows`: meta checks on the table
- `test_the_table_is_present_and_not_empty`: meta checks on the table
- `test_transliteration_rows`: further golden subsets
- `test_plain_field_titles_match_the_golden_table`: further golden subsets
- `test_fields_places_sequences_leaves_and_collisions_match_the_golden_table`: further golden subsets
- `test_recording_sequences_read_the_question_after_its_own_section_code`: further golden subsets
- `test_workshop_file_names_match_the_golden_table`: further golden subsets
- `test_collisions_get_a_stable_suffix`: rules already pinned by golden rows
- `test_an_estimated_time_is_left_out_and_never_invented`: rules already pinned by golden rows
- `test_unknown_fields_are_left_out`: rules already pinned by golden rows
- `test_150_character_file_limit_cuts_subject_then_craft_then_place_but_never_the_tail`: rules already pinned by golden rows
- `test_windows_reserved_stems_and_empty_names_are_guarded`: rules already pinned by golden rows
- `test_content_disposition_carries_ascii_and_utf8_names`: same header rule as test 23
- `test_the_portal_word_is_this_repositorys`: portal word, date zone and capture time details
- `test_exports_are_dated_in_ist_and_templates_are_not`: portal word, date zone and capture time details
- `test_an_estimated_capture_time_is_left_out`: portal word, date zone and capture time details

`test_provider_secret_hygiene.py`

- `test_gemini_authenticates_with_the_header_google_documents`: header choice
- `test_a_failed_measurement_tells_the_researcher_what_to_do_and_nothing_else`: failure wording
- `test_a_failed_transcription_names_the_fault_not_the_providers_words`: failure wording
- `test_a_refused_gemini_key_reports_the_status_without_the_body`: failure wording
- `test_a_failed_refinement_leaves_the_transcript_and_says_so`: failure wording
- `test_redact_secrets_leaves_ordinary_text_alone`: no-op path

`test_rate_limit.py`

- `test_the_refusal_carries_retry_after_the_limit_and_no_store`: header detail
- `test_a_cors_preflight_is_never_limited`: bucket keying variants
- `test_two_bearer_tokens_get_two_allowances`: bucket keying variants
- `test_the_hop_counted_forwarded_address_is_the_identity`: bucket keying variants
- `test_a_shared_window_overrides_the_local_bucket_when_one_exists`: bucket keying variants
- `test_the_awaiting_approval_refusal_is_not_charged_either`: not-charged paths
- `test_a_malformed_sign_in_body_is_not_charged`: not-charged paths
- `test_a_401_on_an_ordinary_route_costs_nothing`: not-charged paths
- `test_a_refund_returns_a_token_without_exceeding_the_capacity`: refund and eviction internals
- `test_a_refund_does_not_resurrect_an_evicted_identity`: refund and eviction internals
- `test_an_exhausted_bucket_reports_how_long_to_wait`: refund and eviction internals
- `test_rotating_the_left_most_forwarded_address_does_not_buy_a_fresh_allowance`: covered by test_rate_limit_identity_trust
- `test_rotating_the_left_most_forwarded_address_does_not_buy_fresh_sign_in_guesses`: covered by test_rate_limit_identity_trust
- `test_unverified_bearer_strings_do_not_buy_fresh_allowances`: covered by test_rate_limit_identity_trust

`test_rate_limit_identity_trust.py`

- `test_the_credential_bucket_uses_the_hop_counted_address`: same rule as test 1

`test_rate_limit_install.py`

- `test_the_limiter_is_mounted_inside_cors_and_outside_the_error_handler`: middleware order, covered by test 3
- `test_a_fresh_clone_has_no_rate_limit_middleware_at_all`: config plumbing
- `test_the_configured_numbers_are_the_only_two_the_installer_passes`: config plumbing
- `test_the_installer_reports_that_it_installed_nothing_when_the_flag_is_off`: config plumbing

`test_release_fingerprint.py`

- `test_line_endings_caches_and_runtime_files_do_not_change_it`: stability variant

`test_release_workflow_policy.py`

- `test_backend_deploy_runs_only_from_main_behind_checks_and_a_protected_environment`: source-text checks of workflow triggers
- `test_backend_deploy_pins_the_host_key_from_a_secret`: source-text checks of workflow triggers
- `test_android_publish_runs_only_for_main_commits_in_a_protected_environment`: source-text checks of workflow triggers
- `test_release_gate_credentials_only_reach_main`: source-text checks of workflow triggers
- `test_frontend_deploy_dispatch_is_bound_to_main`: source-text checks of workflow triggers
- `test_recover_backend_is_bound_to_main_and_the_backend_environment`: source-text checks of workflow triggers

`test_request_validation_errors.py`

- `test_a_blank_string_in_a_nullable_non_text_field_becomes_none`: normaliser internals
- `test_an_any_field_keeps_its_blank_string`: normaliser internals
- `test_a_nested_model_is_normalised_by_its_own_validator`: normaliser internals
- `test_a_whitespace_required_toolkit_name_fails_like_an_empty_one`: normaliser internals
- `test_a_plain_blank_text_model_keeps_its_own_config`: normaliser internals
- `test_non_dict_input_passes_through_untouched`: normaliser internals
- `test_a_plain_basemodel_is_not_normalised`: normaliser internals
- `test_a_single_craft_id_and_artisan_id_are_enough_for_the_names`: name derivation variants
- `test_typed_names_are_kept_as_sent`: name derivation variants
- `test_an_artisan_without_a_craft_gets_the_human_message`: name derivation variants
- `test_place_falls_back_to_the_artisan_location`: name derivation variants
- `test_only_the_requested_columns_are_derived`: name derivation variants
- `test_an_interview_place_comes_from_its_first_artisan_and_is_optional`: name derivation variants
- `test_labels_are_humanised_field_names`: error wording and labels
- `test_each_error_type_reads_as_a_sentence`: error wording and labels
- `test_the_body_drops_input_ctx_and_url_and_joins_unique_messages`: error wording and labels
- `test_a_validation_error_raised_inside_a_route_goes_through_the_same_handler`: error wording and labels
- `test_old_clients_joining_msg_now_read_sentences`: error wording and labels

`test_requestable_contract.py`

- `test_every_web_reader_decodes_the_route_through_the_one_parser`: source-text checks of the web parser
- `test_the_parser_names_the_same_two_keys_the_server_sends`: source-text checks of the web parser

`test_response_compression.py`

- `test_a_client_that_did_not_ask_for_gzip_gets_none`: middleware no-op paths
- `test_a_docx_is_left_alone`: middleware no-op paths
- `test_a_body_below_the_floor_is_left_alone`: middleware no-op paths
- `test_an_already_encoded_body_is_never_encoded_twice`: middleware no-op paths
- `test_a_bodiless_response_is_untouched`: middleware no-op paths
- `test_an_existing_vary_is_appended_to_rather_than_replaced`: middleware no-op paths

`test_runtime_database_url.py`

- `test_a_direct_remote_dsn_is_left_to_size_its_own_pool`: DSN shaping variants
- `test_an_operator_who_names_a_limit_gets_it_whatever_the_shape`: DSN shaping variants
- `test_pooling_is_asked_per_dsn_and_not_read_from_settings`: DSN shaping variants
- `test_the_existing_query_survives_byte_for_byte`: DSN shaping variants
- `test_the_netloc_is_never_rebuilt`: DSN shaping variants
- `test_something_that_is_not_a_postgres_dsn_is_left_alone`: DSN shaping variants

`test_schema_conditional_get.py`

- `test_a_first_fetch_carries_a_weak_etag_and_a_zero_lifetime`: header and size details
- `test_the_tag_is_a_digest_of_the_bytes_that_were_sent`: header and size details
- `test_the_body_is_unchanged_by_the_etag`: header and size details
- `test_the_304_is_smaller_than_the_body_by_orders_of_magnitude`: header and size details
- `test_the_200_carries_vary_when_the_middleware_compresses_it`: header and size details
- `test_the_200_carries_no_vary_when_the_client_refuses_gzip`: header and size details
- `test_the_304_carries_vary_even_without_gzip`: header and size details
- `test_the_304_carries_the_cors_headers_a_browser_needs_to_finish_revalidating`: header and size details
- `test_a_star_matches_anything`: If-None-Match parsing variants
- `test_a_tag_inside_a_list_still_matches`: If-None-Match parsing variants
- `test_the_weakness_prefix_is_ignored_in_the_comparison`: If-None-Match parsing variants
- `test_a_non_matching_validator_gets_the_whole_body`: If-None-Match parsing variants
- `test_if_none_match_matches`: If-None-Match parsing variants
- `test_the_tag_moves_for_a_change_the_version_digest_does_not_cover`: covered by test 17
- `test_the_measured_sizes_are_still_in_the_range_the_docs_claim`: documented size range

`test_secret_verdicts.py`

- `test_the_fingerprint_is_stable_for_one_value_and_distinct_between_values`: verdict bookkeeping and display
- `test_a_passing_verdict_on_an_environment_key_outlives_the_process`: verdict bookkeeping and display
- `test_a_failing_verdict_persists_with_its_reason`: verdict bookkeeping and display
- `test_the_listing_shows_the_stored_verdict_for_an_environment_key`: verdict bookkeeping and display
- `test_removing_the_environment_key_leaves_nothing_verified`: verdict bookkeeping and display
- `test_putting_the_key_back_makes_the_old_verdict_true_again`: verdict bookkeeping and display
- `test_a_ui_entered_key_still_records_its_verdict_on_its_own_row`: verdict bookkeeping and display
- `test_saving_a_key_through_the_ui_resets_its_verdict_as_before`: verdict bookkeeping and display
- `test_an_override_hides_the_environment_verdict_and_deleting_it_gives_it_back`: verdict bookkeeping and display
- `test_a_persisted_verdict_leaves_the_engine_rankable_after_a_restart`: verdict bookkeeping and display
- `test_a_rotated_key_refreezes_the_engine_it_used_to_thaw`: verdict bookkeeping and display
- `test_the_override_really_is_unreadable_and_the_environment_value_is_what_resolves`: override display and hints
- `test_revealing_an_unreadable_override_says_the_value_came_from_the_environment`: override display and hints
- `test_the_hint_beside_an_unreadable_override_names_the_key_in_force`: override display and hints
- `test_testing_an_unreadable_override_leaves_the_re_enter_flag_alone`: override display and hints
- `test_testing_an_unreadable_override_with_nothing_behind_it_keeps_the_reason`: override display and hints
- `test_pressing_test_on_an_unreadable_override_does_not_thaw_the_engine`: override display and hints
- `test_a_readable_override_is_still_the_database_with_its_own_hint`: override display and hints

`test_web_proxy_viewer_address.py`

- `test_without_the_header_the_hop_count_still_decides`: variants
- `test_ipv6_viewers_are_normalised`: variants
- `test_forgot_password_budget_is_per_visitor_behind_the_proxy`: variants

`test_xlsx_dimension_bounds.py`

- `test_a_declared_dimension_does_not_pad_every_row_to_its_width`: ordinary-read paths
- `test_an_ordinary_workbook_still_reads`: ordinary-read paths

`test_xlsx_report.py`

- `test_declared_parts_all_exist`: further package and formatting checks
- `test_every_relationship_resolves`: further package and formatting checks
- `test_openpyxl_can_read_it_back`: further package and formatting checks
- `test_the_equals_sign_the_researcher_typed_survives`: further package and formatting checks
- `test_no_rich_text_run_is_empty`: further package and formatting checks
- `test_overview_links_point_at_sheets_that_exist`: further package and formatting checks
- `test_transcript_renders_as_formatting_not_as_markdown`: further package and formatting checks
- `test_underscores_are_left_alone`: further package and formatting checks
- `test_prose_cells_are_wrapped_and_given_room`: further package and formatting checks
- `test_no_run_carries_an_empty_font`: further package and formatting checks
- `test_every_annual_plan_xml_part_parses`: annual plan repeats of the same checks
- `test_no_illegal_codepoint_reaches_an_annual_plan_workbook`: annual plan repeats of the same checks
- `test_no_annual_plan_text_cell_was_written_as_a_formula`: annual plan repeats of the same checks
- `test_no_annual_plan_cell_exceeds_the_excel_character_ceiling`: annual plan repeats of the same checks
- `test_no_annual_plan_rich_text_run_is_empty`: annual plan repeats of the same checks
- `test_annual_plan_sheet_titles_are_legal_and_unique`: annual plan repeats of the same checks
- `test_an_equals_sign_in_a_ministrys_venue_survives_the_export`: annual plan repeats of the same checks

`test_xlsx_table_value_rows.py`

- `test_a_name_error_over_a_formula_is_a_KNOWN_GAP_and_reads_as_content`: reader edge cases
- `test_a_value_row_and_a_text_row_agree_except_on_dates`: reader edge cases
- `test_the_error_family_reads_as_empty_in_both_readers_when_no_formula_is_behind_it`: reader edge cases
- `test_load_value_sheets_refuses_a_non_workbook_with_the_magic_byte_sentence`: reader edge cases

### Parametrize lists cut down

- `test_app_release_version_code.py::test_the_version_code_is_stored_as_sent`: 4 to 3 cases
- `test_request_validation_errors.py::test_an_underivable_name_is_a_readable_422_and_never_a_500`: 5 to 3 cases
- `test_s3_object_exists.py::test_object_exists_separates_missing_from_unknown`: 7 to 3 cases
- `test_xlsx_table_value_rows.py::test_a_ref_error_over_a_formula_still_reports_the_formula`: 5 to 3 cases

### Kept

- `test_android_location_compat.py`: KEEP 3: an Android body with the district only in metadata still creates; none at all is refused; KEEP 2: lifted metadata reaches the columns exports read; 3 of 7 tests kept
- `test_app_release_version_code.py`: KEEP 2: the version code is stored as sent; 1 of 3 tests kept
- `test_app_url_guard.py`: KEEP 1: production refuses a local or plain-HTTP app URL; 1 of 5 tests kept
- `test_app_version_cardinality.py`: KEEP 1: caller-chosen version data cannot grow memory or rows without bound; 3 of 5 tests kept
- `test_bundle_import_body_bound.py`: KEEP 1: oversized bundle bodies are cut off or refused before reading; 2 of 2 tests kept
- `test_code_scanning_hardening.py`: KEEP 1: a bad proxy entry is never echoed into the log; KEEP 1: address matching runs in linear time; KEEP 2: spreadsheet cells drop XML-illegal characters; 3 of 7 tests kept
- `test_conftest_database_gate.py`: KEEP 2: the suite never writes to a remote database; 4 of 7 tests kept
- `test_cross_portal_shared_modules.py`: KEEP 3: the shared module matches the other portal; 1 of 2 tests kept
- `test_csv_formula_neutralisation.py`: KEEP 1: every CSV export neutralises formulas; 3 of 4 tests kept
- `test_export_text_encoding.py`: KEEP 2: CSV exports carry a byte-order mark so Indic text survives; 1 of 2 tests kept
- `test_forwarded_client_trust.py`: KEEP 1: only our proxies choose the client address; 7 of 10 tests kept
- `test_idempotency_body_bound.py`: KEEP 1: an oversized body is streamed, never buffered; 1 of 1 tests kept
- `test_idempotency_key.py`: KEEP 2: a repeat writes no duplicate; keys are per account and per body; failures are not remembered; KEEP 2: running, killed and stale requests are taken over exactly once; KEEP 1: scoped tokens and other callers never read a stored answer; KEEP 2: the real app installs it and the store round-trips; 12 of 19 tests kept
- `test_idempotency_revoked_replay.py`: KEEP 1: revoked, deleted and scoped callers are never served a stored answer; 3 of 4 tests kept
- `test_interview_version.py`: KEEP 2: interview versions refuse lost updates and move on real changes; 5 of 10 tests kept
- `test_naming.py`: KEEP 7: titles, recordings, exports and files match the golden naming table; KEEP 7: object keys and download names are ASCII with the UTF-8 name alongside; KEEP 3: the sibling portal carries the same table and implementation; 8 of 24 tests kept
- `test_provider_secret_hygiene.py`: KEEP 1: provider keys never reach URLs, stored columns or error text; 4 of 10 tests kept
- `test_rate_limit.py`: KEEP 1: the limiter and the sign-in budget hold and cannot be bought fresh; KEEP 5: health probes are never limited; 7 of 21 tests kept
- `test_rate_limit_identity_trust.py`: KEEP 1: forwarded prefixes and unverified bearers never buy a fresh bucket; 4 of 5 tests kept
- `test_rate_limit_install.py`: KEEP 3: a refused request still carries the CORS header the browser needs; 1 of 5 tests kept
- `test_release_fingerprint.py`: KEEP 5: code changes move the release fingerprint health reports; 2 of 3 tests kept
- `test_release_workflow_policy.py`: KEEP 1: no workflow trusts an unpinned SSH host key; KEEP 1: the pin script refuses without a key and writes a strict known_hosts; 3 of 9 tests kept
- `test_request_dto_contract.py`: KEEP 3: every request body a client sends validates against its route; 2 of 2 tests kept
- `test_request_validation_errors.py`: KEEP 3: blank optional strings are null, blank required ones fail, extra keys are refused; KEEP 3: the shipped Android tool body validates and a nameless tool is refused; KEEP 2: explicit clears, derived names never overwrite sent ones, and no 500s; KEEP 1: validation logs paths, never values; KEEP 3: a malformed JSON body is one readable sentence; 11 of 29 tests kept
- `test_requestable_contract.py`: KEEP 3: the envelope keys, the cap and paging to the last row; 3 of 5 tests kept
- `test_response_compression.py`: KEEP 3: compressed bodies round-trip, ranges keep offsets, Vary is set; 3 of 9 tests kept
- `test_runtime_database_url.py`: KEEP 5: local DSNs untouched, pooled DSNs get the pooler flags, explicit parameters win; 3 of 9 tests kept
- `test_s3_object_exists.py`: KEEP 2: a missing object is told apart from an unknown answer; 1 of 1 tests kept
- `test_schema_conditional_get.py`: KEEP 3: the schema tag answers 304 and moves when the schema changes; KEEP 1: the tag is no way past the identity check; 5 of 20 tests kept
- `test_secret_verdicts.py`: KEEP 1: stored verdicts hold no trace of a key and go stale when the key changes; 5 of 23 tests kept
- `test_web_proxy_viewer_address.py`: KEEP 1: the viewer address is believed only with the right secret; 3 of 6 tests kept
- `test_xlsx_dimension_bounds.py`: KEEP 1: oversized or inflating workbooks are cut or refused; 3 of 5 tests kept
- `test_xlsx_report.py`: KEEP 2: exported workbooks are valid, never formulas, within Excel's limits; 6 of 23 tests kept
- `test_xlsx_table_value_rows.py`: KEEP 2: imports report formula errors and both loaders read the same sheets; 2 of 6 tests kept

## AI features, providers, model downloads and allowances

25 files and 665 tests before; 24 files and 140 tests after.

### Deleted files

- `test_stage_help_copy.py`: help copy (6 tests)

### Deleted tests

`test_ai_chunk_decode_hardened.py`

- `test_a_stored_file_is_decoded_by_the_allow_listed_ffmpeg`: same rule for a stored file

`test_ai_features.py`

- `test_every_module_imports_without_the_optional_dependencies`: import hygiene
- `test_importing_the_package_does_not_pull_in_a_heavy_dependency`: import hygiene
- `test_public_surface_is_what_init_advertises`: import hygiene
- `test_master_switch_alone_enables_nothing`: flag parsing variants and documentation meta
- `test_capability_flag_alone_enables_nothing`: flag parsing variants and documentation meta
- `test_a_nonsense_flag_value_is_a_note_not_a_crash`: flag parsing variants and documentation meta
- `test_every_variable_the_code_reads_is_documented`: flag parsing variants and documentation meta
- `test_settings_survive_every_variable_being_set_at_once`: flag parsing variants and documentation meta
- `test_disabled_capability_raises_feature_disabled`: error classes and messages
- `test_disabled_beats_a_bad_image`: error classes and messages
- `test_a_disabled_call_is_catchable_as_the_base_error`: error classes and messages
- `test_enabled_without_the_local_package_raises_dependency_missing`: error classes and messages
- `test_vectorisation_without_vtracer_or_a_key_explains_both_options`: error classes and messages
- `test_enabled_hosted_provider_without_a_key_raises_not_configured`: error classes and messages
- `test_an_unknown_provider_id_lists_the_real_ones`: error classes and messages
- `test_an_explicit_provider_is_never_silently_swapped`: error classes and messages
- `test_a_provider_that_does_not_implement_the_capability_is_rejected`: error classes and messages
- `test_sniff_reads_png_and_jpeg_headers`: source loading helpers
- `test_load_source_accepts_bytes_and_paths`: source loading helpers
- `test_load_source_refuses_what_it_cannot_identify`: source loading helpers
- `test_a_missing_file_is_a_typed_error_not_an_oserror`: source loading helpers
- `test_probe_reports_dormant_on_a_default_installation`: probe display and cost declarations
- `test_probe_distinguishes_the_master_switch_from_the_capability_switch`: probe display and cost declarations
- `test_probe_names_the_missing_package_when_the_flags_are_on`: probe display and cost declarations
- `test_probe_is_json_safe`: probe display and cost declarations
- `test_every_provider_declares_its_resource_cost_and_how_it_was_established`: probe display and cost declarations
- `test_hosted_separation_declares_the_pillow_it_needs`: probe display and cost declarations
- `test_format_probe_is_readable_and_says_how_to_turn_it_on`: probe display and cost declarations
- `test_a_spent_deadline_refuses_to_start_more_work`: deadline and logging helpers
- `test_a_live_deadline_hands_out_what_is_left`: deadline and logging helpers
- `test_warn_once_says_it_once`: deadline and logging helpers
- `test_errors_serialise_for_a_future_route`: deadline and logging helpers

`test_ai_features_providers.py`

- `test_hosted_background_removal_returns_the_cutout`: adapter happy paths
- `test_hosted_vectorisation_flags_the_watermark`: adapter happy paths
- `test_production_mode_is_only_ever_chosen_deliberately`: adapter happy paths
- `test_out_of_credit_is_a_provider_failure_with_a_way_out`: provider error classification and wording
- `test_rate_limiting_carries_the_retry_hint`: provider error classification and wording
- `test_a_rejected_key_is_a_configuration_problem_not_a_failure`: provider error classification and wording
- `test_a_timeout_is_typed_and_suggests_the_queue`: provider error classification and wording
- `test_an_unreachable_host_never_escapes_as_a_requests_error`: provider error classification and wording
- `test_the_deadline_reaches_the_socket`: provider error classification and wording
- `test_vendor_error_bodies_are_summarised_whatever_shape_they_are`: provider error classification and wording
- `test_hosted_separation_without_pillow_says_so_before_spending_a_credit`: provider error classification and wording
- `test_background_removal_is_available_where_separation_is_not`: provider error classification and wording

`test_ai_layer_history.py`

- `test_the_history_is_newest_first_and_carries_declines`: history ordering and display
- `test_a_layer_never_decided_on_has_an_empty_history`: history ordering and display
- `test_the_workshop_history_names_who_did_what_newest_first`: history ordering and display
- `test_an_admin_reads_the_same_history`: history ordering and display
- `test_one_layer_comes_back_with_its_full_text_and_history`: history ordering and display
- `test_a_declined_layer_is_still_readable_with_its_decline`: history ordering and display

`test_ai_layers.py`

- `test_the_stage_table_is_not_writable`: source and executor meta checks
- `test_the_executor_has_no_entry_for_the_stage_table`: source and executor meta checks
- `test_this_module_never_writes_a_stage_entry`: source and executor meta checks
- `test_no_route_in_the_layer_family_calls_a_provider`: source and executor meta checks
- `test_the_layer_table_cannot_name_a_place_in_stage_data`: source and executor meta checks
- `test_the_two_source_pointers_are_deleted_the_same_way`: source and executor meta checks
- `test_creating_a_layer_is_always_an_insert`: provenance field details
- `test_a_created_layer_records_its_source_as_exactly_one_pointer`: provenance field details
- `test_a_source_that_is_both_or_neither_is_refused_on_the_way_out_of_the_database`: provenance field details
- `test_unrecorded_is_a_value_and_not_a_null`: provenance field details
- `test_the_time_the_model_ran_is_never_invented`: provenance field details
- `test_language_multi_survives_verbatim`: provenance field details
- `test_the_tier_is_recorded_and_is_not_a_ranking`: provenance field details
- `test_the_plan_s_chains_are_accepted`: chain vocabulary internals
- `test_a_rung_that_cannot_sit_there_is_refused_by_name`: chain vocabulary internals
- `test_a_raw_rung_must_come_from_media_and_the_rungs_above_it_must_not`: chain vocabulary internals
- `test_a_derived_layer_must_name_its_parent_s_kind`: chain vocabulary internals
- `test_every_kind_can_be_created_somehow`: chain vocabulary internals
- `test_the_verbs_sit_where_the_law_says_and_nowhere_else`: chain vocabulary internals
- `test_a_supplied_source_carries_the_words_and_names_no_row`: chain vocabulary internals
- `test_an_over_long_note_already_stored_is_still_readable`: payload shape details
- `test_a_translation_must_name_both_ends`: payload shape details
- `test_a_translation_writes_its_target_into_the_plain_language_column_too`: payload shape details
- `test_only_a_translation_may_carry_a_language_pair`: payload shape details
- `test_a_prose_kind_with_no_prose_is_refused`: payload shape details
- `test_a_structured_kind_with_no_payload_is_refused`: payload shape details
- `test_a_payload_is_wrapped_for_the_driver_and_so_is_an_absent_one`: payload shape details
- `test_prose_may_carry_structure_beside_it`: payload shape details
- `test_a_refined_transcript_is_not_registered_as_a_raw_one`: transcript rung classification
- `test_an_unrefined_transcript_is_one_rung_despite_the_formatting_header`: transcript rung classification
- `test_the_decision_never_consults_todays_transcription_mode`: transcript rung classification
- `test_a_row_with_no_provider_text_is_the_weakest_claim_and_not_a_confident_one`: transcript rung classification
- `test_a_person_s_correction_is_indistinguishable_from_a_model_s_rewrite`: transcript rung classification
- `test_a_recording_with_nothing_transcribed_is_refused_with_the_next_move`: transcript rung classification
- `test_a_new_layer_is_inert`: transcript rung classification
- `test_withdrawing_something_nobody_accepted_says_what_to_do_instead`: wire format and list display
- `test_acceptance_is_explicit_on_the_wire`: wire format and list display
- `test_the_payload_carries_the_whole_provenance_in_camel_case`: wire format and list display
- `test_a_list_carries_a_preview_and_not_the_transcript`: wire format and list display
- `test_the_preview_is_one_line_because_a_transcript_starts_with_a_speaker_label`: wire format and list display
- `test_a_malformed_row_renders_with_no_source_rather_than_taking_out_the_list`: wire format and list display
- `test_the_chain_walk_finds_the_recording_a_layer_stands_on`: wire format and list display
- `test_a_chain_that_cannot_be_walked_names_no_recording`: wire format and list display
- `test_every_payload_states_whether_its_text_was_withheld`: wire format and list display
- `test_the_kind_narrowing_used_by_the_list_never_raises_on_a_bad_row`: wire format and list display
- `test_a_decision_is_serialised_for_the_client_too`: wire format and list display
- `test_deleting_a_layer_touches_one_row_and_two_columns`: wire format and list display
- `test_the_refusal_survives_a_derived_row_whose_kind_is_not_in_the_vocabulary`: delete variants
- `test_a_layer_whose_derived_rows_are_all_deleted_may_go`: delete variants
- `test_deleting_a_deleted_layer_is_refused_rather_than_stamped_twice`: delete variants
- `test_a_different_machine_or_model_is_not_a_duplicate`: duplicate-check variants
- `test_a_declined_layer_does_not_block_registering_it_again`: duplicate-check variants
- `test_a_malformed_stored_row_does_not_block_the_designer_in_front_of_us`: duplicate-check variants
- `test_a_designer_reaches_the_handler_and_then_the_workshop_check`: routing and heading copy
- `test_the_kind_vocabulary_is_the_plan_s_chains_plus_the_verbs_and_nothing_else`: routing and heading copy
- `test_every_kind_has_a_heading_that_says_a_machine_made_it`: routing and heading copy

`test_ai_layers_on_device.py`

- `test_only_proofread_and_translation_are_accepted_from_a_handset`: field mapping details
- `test_the_tier_is_tier_2_and_the_provider_is_the_runtime`: field mapping details
- `test_the_passage_the_model_was_given_is_recorded_as_the_source`: field mapping details
- `test_a_translation_records_its_target_and_an_unrecorded_source_language`: field mapping details
- `test_the_planner_is_the_shared_one_and_not_a_copy`: wiring checks
- `test_the_route_calls_no_provider_and_neither_money_gate`: wiring checks
- `test_a_designer_meets_the_workshop_check_next`: gate order
- `test_the_android_body_and_this_schema_name_the_same_keys`: client key list, covered by test_request_dto_contract

`test_ai_provider_replies.py`

- `test_the_deployment_defaults_are_the_approved_current_models`: model defaults and request parameters
- `test_reasoning_openai_models_are_sent_no_temperature`: model defaults and request parameters
- `test_billing_and_timeouts_are_named_for_what_they_are`: failure naming
- `test_a_gemini_block_on_a_verb_is_reported_as_declined`: failure naming
- `test_an_anthropic_refusal_says_declined_rather_than_try_again`: failure naming
- `test_measurement_moves_to_the_fallback_model_when_the_first_is_missing`: fallback variants of test 10
- `test_refinement_runs_on_the_gemini_key_when_there_is_no_openai_key`: fallback variants of test 10
- `test_a_caption_moves_to_the_fallback_model_when_the_first_is_missing`: fallback variants of test 10

`test_ai_verbs.py`

- `test_a_translation_names_its_source_and_changes_nothing_about_it`: provenance field details
- `test_the_provider_and_model_are_read_off_the_answer`: provenance field details
- `test_an_answer_that_named_nothing_records_unrecorded_in_that_word`: provenance field details
- `test_the_tier_is_an_argument_with_no_default`: provenance field details
- `test_the_moment_the_model_ran_is_never_invented`: provenance field details
- `test_an_expansion_can_only_ever_stand_on_supplied_words`: provenance field details
- `test_nothing_can_be_derived_from_an_expansion`: provenance field details
- `test_no_key_configured_is_its_own_class_because_it_is_its_own_status_code`: error classes and language passthrough
- `test_an_empty_answer_and_a_failed_one_are_both_refused_but_are_not_the_same_thing`: error classes and language passthrough
- `test_a_language_name_this_fleet_actually_uses_is_accepted`: error classes and language passthrough
- `test_an_absent_language_stays_absent_rather_than_becoming_english`: error classes and language passthrough
- `test_a_translation_records_both_ends_on_the_row`: error classes and language passthrough
- `test_a_caption_keeps_the_models_confidence_labelled_as_uncalibrated`: caption and subtitle payload details
- `test_a_caption_with_no_confidence_carries_no_payload_rather_than_a_zero`: caption and subtitle payload details
- `test_a_caption_language_is_asked_of_the_model_and_not_merely_recorded_on_the_row`: caption and subtitle payload details
- `test_multi_is_neither_asked_for_nor_recorded_as_a_caption_language`: caption and subtitle payload details
- `test_subtitles_carry_their_cues_as_the_content_and_a_reading_as_the_text`: caption and subtitle payload details
- `test_subtitles_cannot_be_derived_from_a_transcript`: caption and subtitle payload details
- `test_no_engine_that_returns_timings_is_a_503_and_not_a_422`: subtitle format and label details
- `test_a_stored_subtitle_layer_renders_as_both_formats`: subtitle format and label details
- `test_asking_for_the_subtitles_of_something_that_is_not_subtitles_is_refused_by_name`: subtitle format and label details
- `test_an_unknown_subtitle_format_names_the_ones_that_exist`: subtitle format and label details
- `test_a_downloaded_subtitle_can_carry_its_speaker_labels_in_either_format`: subtitle format and label details
- `test_asking_for_labels_a_layer_does_not_carry_is_refused_with_the_next_move`: subtitle format and label details
- `test_the_speaker_labels_on_a_layer_are_labels_and_not_provider_ids`: subtitle format and label details
- `test_a_single_voice_is_not_labelled_on_the_layer_either`: subtitle format and label details
- `test_the_scribe_parser_keeps_the_word_timings_the_transcript_path_throws_away`: provider timing parser internals
- `test_a_scribe_word_with_no_timings_is_counted_out_loud_and_not_lost_in_silence`: provider timing parser internals
- `test_a_deepgram_sentence_inside_both_ceilings_keeps_its_own_boundaries`: provider timing parser internals
- `test_a_deepgram_sentence_over_a_ceiling_is_emitted_as_its_measured_words`: provider timing parser internals
- `test_a_response_with_sentences_and_no_word_array_keeps_the_sentence`: provider timing parser internals
- `test_a_partly_timed_word_array_never_loses_the_words_it_cannot_time`: provider timing parser internals
- `test_words_that_account_for_the_sentence_are_still_preferred`: provider timing parser internals
- `test_a_response_with_no_sentences_at_all_still_falls_back_to_words`: provider timing parser internals
- `test_a_long_deepgram_sentence_reaches_the_layer_with_no_estimated_timings`: provider timing parser internals
- `test_a_sentence_with_no_measured_words_reaches_the_layer_marked_as_estimated`: provider timing parser internals
- `test_whisper_is_left_out_of_the_timed_chain_by_name`: vocabulary and wiring meta checks
- `test_every_verb_produces_a_kind_the_database_knows`: vocabulary and wiring meta checks
- `test_the_migration_widens_the_source_check_rather_than_adding_a_second_one`: vocabulary and wiring meta checks
- `test_the_verb_vocabulary_and_the_meter_agree`: vocabulary and wiring meta checks
- `test_the_verb_module_never_calls_a_provider`: vocabulary and wiring meta checks
- `test_sending_both_a_layer_and_words_is_refused_with_a_sentence`: body and message details
- `test_the_expand_route_has_no_way_to_name_a_layer`: body and message details
- `test_every_media_verb_says_which_files_it_can_work_on`: body and message details
- `test_each_verb_gate_refuses_with_a_sentence_about_that_verb_and_not_about_dictation`: body and message details
- `test_a_run_that_reached_a_provider_is_counted_even_when_it_is_then_refused`: covered by test 63
- `test_a_layer_kind_this_build_has_never_heard_of_is_a_sentence_and_not_a_500`: display and allowed-path checks
- `test_the_speaker_flag_is_actually_wired_to_the_download_route`: display and allowed-path checks
- `test_the_subtitle_download_is_readable_by_anyone_who_can_open_the_workshop`: display and allowed-path checks

`test_answer_drafts.py`

- `test_parse_answers_keeps_only_asked_non_empty_answers`: parser and prompt details
- `test_the_prompt_numbers_questions_and_forbids_inference`: parser and prompt details
- `test_a_persons_edit_keeps_the_machine_provenance`: provenance and section bookkeeping
- `test_the_ordinary_save_path_applies_the_origin_rule`: provenance and section bookkeeping
- `test_accept_labels_kept_and_edited_answers_and_skips_empty`: provenance and section bookkeeping
- `test_dismiss_marks_the_sections_pending_drafts`: provenance and section bookkeeping
- `test_accept_refuses_a_question_outside_the_section`: provenance and section bookkeeping
- `test_the_flag_defaults_to_off`: flag default, covered by test 6
- `test_exports_mark_a_machine_suggested_answer`: export origin markers
- `test_the_text_export_and_the_answer_sheet_carry_the_origin`: export origin markers
- `test_the_consolidated_csv_carries_the_origin_in_its_last_column`: export origin markers
- `test_a_merge_fill_keeps_the_answers_origin`: export origin markers

`test_asr_model_download.py`

- `test_every_published_artifact_states_what_was_measured_off_it`: publishing metadata checks
- `test_a_file_without_a_full_lower_case_digest_cannot_be_published`: publishing metadata checks
- `test_a_file_name_that_is_not_a_bare_name_cannot_be_published`: publishing metadata checks
- `test_an_artifact_with_no_measured_language_cannot_be_published`: publishing metadata checks
- `test_an_artifact_id_is_a_bare_directory_name`: publishing metadata checks
- `test_the_apk_pins_the_same_files_this_deployment_serves`: publishing metadata checks
- `test_the_apk_and_the_server_agree_on_which_languages_were_measured`: publishing metadata checks
- `test_the_manifest_publishes_the_digest_of_the_bytes_on_disk`: publishing metadata checks
- `test_the_manifest_answers_when_the_bytes_have_not_been_published`: manifest display
- `test_the_manifest_says_so_when_this_deployment_hosts_no_models_at_all`: manifest display
- `test_the_manifest_never_hands_out_a_host_it_was_told`: manifest display
- `test_the_manifest_is_not_cacheable_and_says_what_its_digest_is_for`: manifest display
- `test_one_artifact_can_be_read_on_its_own`: manifest display
- `test_a_closed_range_and_a_suffix_range_both_land_on_the_right_bytes`: range and HEAD variants
- `test_a_range_that_starts_past_the_end_is_416_and_names_the_real_size`: range and HEAD variants
- `test_a_range_header_that_cannot_be_parsed_is_a_400_and_not_a_silent_whole_file`: range and HEAD variants
- `test_two_ranges_in_one_request_come_back_as_multipart`: range and HEAD variants
- `test_a_head_reports_the_length_and_the_digest_without_sending_the_file`: range and HEAD variants
- `test_a_head_answers_the_same_way_about_a_range_as_a_get_would`: range and HEAD variants
- `test_a_directory_standing_in_for_a_file_is_refused`: file serving variants
- `test_two_concurrent_downloads_each_get_their_own_bytes`: file serving variants
- `test_the_second_file_of_the_artifact_is_served_too`: file serving variants
- `test_the_accounts_that_run_design_workshops_may_download_the_model`: file serving variants
- `test_the_file_is_hashed_once_and_then_remembered`: caching and settings details
- `test_publishing_by_rename_is_noticed_even_when_the_timestamps_are_preserved`: caching and settings details
- `test_an_in_place_overwrite_that_restores_the_timestamps_is_still_noticed`: caching and settings details
- `test_the_store_directory_is_read_from_asr_model_dir_and_blank_means_unset`: caching and settings details
- `test_the_model_download_is_not_behind_the_dictation_cap_or_the_consent_gate`: caching and settings details

`test_cost_integrity.py`

- `test_material_lines_that_add_up_to_the_declared_subtotal_agree`: subtotal arithmetic variants
- `test_a_line_added_after_the_subtotal_was_typed_is_caught`: subtotal arithmetic variants
- `test_labour_lines_are_rolled_up_against_their_own_subtotal`: subtotal arithmetic variants
- `test_material_and_labour_are_checked_independently`: subtotal arithmetic variants
- `test_lines_are_matched_to_their_own_sheet_by_entry_id`: subtotal arithmetic variants
- `test_the_tolerance_is_one_rupee`: subtotal arithmetic variants
- `test_a_subtotal_rounded_to_the_whole_rupee_is_not_a_contradiction`: subtotal arithmetic variants
- `test_a_difference_exactly_at_the_tolerance_still_agrees`: subtotal arithmetic variants
- `test_a_difference_just_beyond_the_tolerance_is_a_mismatch`: subtotal arithmetic variants
- `test_a_sheet_with_no_line_items_is_not_reported_as_a_contradiction`: subtotal arithmetic variants
- `test_an_un_itemised_sheet_says_so_rather_than_saying_nothing`: subtotal arithmetic variants
- `test_lines_with_no_declared_subtotal_report_the_total_rather_than_a_mismatch`: subtotal arithmetic variants
- `test_an_empty_string_subtotal_counts_as_not_declared`: subtotal arithmetic variants
- `test_a_line_whose_amount_cannot_be_read_stops_the_check_concluding`: subtotal arithmetic variants
- `test_non_finite_and_unreadable_amounts_are_refused_rather_than_propagated`: subtotal arithmetic variants
- `test_comma_formatted_money_is_read_as_the_number_a_designer_meant`: subtotal arithmetic variants
- `test_a_sheet_with_neither_lines_nor_subtotals_produces_no_warning`: subtotal arithmetic variants
- `test_an_empty_stage_says_nothing_rather_than_failing`: subtotal arithmetic variants
- `test_the_six_cost_heads_match_the_registry_declaration`: subtotal arithmetic variants
- `test_a_stale_total_cost_is_caught_against_the_six_heads`: total-cost variants
- `test_a_current_total_cost_agrees`: total-cost variants
- `test_a_blank_optional_head_counts_as_zero_exactly_as_the_registry_sums_it`: total-cost variants
- `test_a_sheet_with_no_heads_at_all_has_no_total_to_check`: total-cost variants
- `test_an_unreadable_cost_head_stops_the_total_concluding`: total-cost variants
- `test_a_total_cost_never_stored_is_reported_rather_than_flagged`: total-cost variants
- `test_a_price_below_cost_is_named_as_selling_at_a_loss`: margin variants
- `test_the_implied_margin_is_computed_on_cost_and_reported`: margin variants
- `test_a_price_equal_to_cost_is_named_as_no_margin_rather_than_a_loss`: margin variants
- `test_a_zero_total_cost_yields_no_margin_rather_than_a_division_error`: margin variants
- `test_a_missing_expected_price_yields_no_margin`: margin variants
- `test_a_missing_cost_yields_no_margin`: margin variants
- `test_a_declared_margin_contradicting_the_implied_one_is_reported`: margin variants
- `test_a_declared_margin_within_a_point_of_the_implied_one_agrees`: margin variants
- `test_the_margin_tolerance_is_one_percentage_point`: margin variants
- `test_no_declared_margin_is_not_a_finding`: margin variants
- `test_a_declared_margin_with_no_implied_one_to_compare_against_is_not_a_finding`: margin variants
- `test_a_line_naming_a_sheet_that_does_not_exist_is_reported_not_dropped`: orphan-line variants
- `test_a_line_naming_no_sheet_at_all_is_an_orphan_too`: orphan-line variants
- `test_an_unsynced_sheet_does_not_adopt_the_lines_that_name_no_sheet`: orphan-line variants
- `test_orphaned_labour_lines_are_reported_with_their_own_kind`: orphan-line variants
- `test_the_orphan_caution_names_the_money_that_is_in_no_sheet`: orphan-line variants
- `test_orphans_do_not_change_any_sheet_total`: orphan-line variants
- `test_an_orphan_with_an_unreadable_amount_is_still_counted`: orphan-line variants
- `test_a_sheet_is_named_by_its_product_when_the_label_is_known`: labels and payload shape
- `test_a_sheet_with_no_resolvable_product_falls_back_to_its_position`: labels and payload shape
- `test_a_sheet_with_no_entry_id_still_produces_findings`: labels and payload shape
- `test_analyse_reports_every_sheet_and_gathers_the_warnings`: labels and payload shape
- `test_the_payload_is_camel_cased_and_json_safe`: labels and payload shape
- `test_a_line_links_to_its_sheet_through_the_real_stage_payload_shape`: labels and payload shape
- `test_every_reported_number_is_finite`: labels and payload shape

`test_market_analysis.py`

- `test_as_number_reads_what_is_stored_and_refuses_what_is_not`: number and quantile helpers
- `test_quantile_matches_linear_interpolation_on_n_minus_one`: number and quantile helpers
- `test_quantile_of_a_single_value_is_that_value`: number and quantile helpers
- `test_quantile_of_an_empty_sample_raises_rather_than_returning_zero`: number and quantile helpers
- `test_describe_withholds_quartiles_below_the_floor`: number and quantile helpers
- `test_describe_reports_quartiles_at_the_floor`: number and quantile helpers
- `test_describe_of_nothing_is_none_not_a_zero_distribution`: number and quantile helpers
- `test_a_band_covering_most_of_the_evidence_is_sound`: price band verdict variants
- `test_a_band_below_the_evidence_is_called_low_and_says_so`: price band verdict variants
- `test_a_band_above_the_evidence_is_called_high`: price band verdict variants
- `test_a_band_missing_the_middle_from_both_sides_is_narrow`: price band verdict variants
- `test_too_few_observations_is_unverifiable_and_never_a_criticism`: price band verdict variants
- `test_a_category_with_no_prices_is_no_evidence_not_a_bad_band`: price band verdict variants
- `test_a_transposed_band_is_read_the_way_it_was_meant`: price band verdict variants
- `test_an_incomplete_band_is_reported_without_pretending_to_judge_it`: price band verdict variants
- `test_a_competitor_is_placed_against_what_buyers_said_not_against_other_sellers`: competitor placement variants
- `test_a_competitor_with_no_buyer_prices_anywhere_is_not_placed`: competitor placement variants
- `test_a_competitor_falls_back_to_the_pooled_buyers_and_says_so`: competitor placement variants
- `test_a_category_matched_sample_is_preferred_and_named`: competitor placement variants
- `test_a_cheap_competitor_is_described_as_below_rather_than_above_nothing`: competitor placement variants
- `test_a_competitor_with_no_price_is_skipped_rather_than_counted_as_zero`: competitor placement variants
- `test_a_swot_point_sharing_vocabulary_with_a_response_is_offered_that_response`: SWOT evidence matching
- `test_a_swot_point_no_respondent_touched_is_reported_unsupported`: SWOT evidence matching
- `test_a_point_that_cited_its_own_evidence_is_supported_and_not_second_guessed`: SWOT evidence matching
- `test_evidence_matching_works_in_a_non_latin_script`: SWOT evidence matching
- `test_a_blank_swot_point_is_dropped_rather_than_reported_unsupported`: SWOT evidence matching
- `test_products_discussed_together_twice_become_one_cluster`: clustering helpers
- `test_clustering_is_stable_and_case_insensitive`: clustering helpers
- `test_a_comma_string_is_read_like_a_tag_list`: clustering helpers
- `test_a_single_respondent_group_dominating_is_said_out_loud`: caution wording
- `test_a_thin_survey_is_flagged_rather_than_dressed_up`: caution wording
- `test_competitor_prices_without_buyer_prices_are_flagged_as_a_different_question`: caution wording
- `test_unsupported_swot_is_reachable_as_its_own_list`: caution wording

`test_market_research.py`

- `test_the_tokeniser_agrees_with_market_analysis`: query planning helpers
- `test_an_odia_keyword_still_has_content_words`: query planning helpers
- `test_content_words_keep_their_order_and_lose_their_repeats`: query planning helpers
- `test_a_bare_keyword_plans_exactly_one_query`: query planning helpers
- `test_facets_narrow_the_query_and_are_capped`: query planning helpers
- `test_the_declared_price_band_never_reaches_a_query`: query planning helpers
- `test_a_keyword_with_no_searchable_word_is_refused`: query planning helpers
- `test_planning_is_stable_across_runs`: query planning helpers
- `test_a_price_field_is_read_the_way_a_person_would_read_it`: price parsing variants
- `test_a_field_with_no_readable_price_returns_nothing_rather_than_a_guess`: price parsing variants
- `test_indian_grouping_is_flagged_so_a_reader_can_check_it`: price parsing variants
- `test_taking_the_lowest_of_several_numbers_is_recorded`: price parsing variants
- `test_a_missing_currency_is_recorded_and_never_invented`: price parsing variants
- `test_currency_hints_normalise_to_iso_codes`: price parsing variants
- `test_the_same_listing_from_two_queries_is_one_listing`: de-duplication helpers
- `test_two_products_on_one_site_stay_two_products`: de-duplication helpers
- `test_duplicates_are_removed_and_counted`: de-duplication helpers
- `test_listings_without_a_url_fall_back_to_their_fields`: de-duplication helpers
- `test_the_fence_catches_accidents_and_leaves_the_premium_product_alone`: outlier fence variants
- `test_a_rejected_price_is_returned_with_the_fence_that_rejected_it`: outlier fence variants
- `test_nothing_is_rejected_from_a_sample_too_small_to_draw_a_fence_on`: outlier fence variants
- `test_a_sample_big_enough_to_describe_is_not_big_enough_to_judge`: outlier fence variants
- `test_the_rejection_floor_is_market_analysis_verdict_floor`: outlier fence variants
- `test_a_sample_with_no_spread_rejects_nothing`: outlier fence variants
- `test_retrieved_products_become_price_observations_market_analysis_can_use`: observation wrapping details
- `test_every_retrieved_observation_carries_its_url_and_its_timestamp`: observation wrapping details
- `test_retrieved_prices_cannot_move_a_competitors_position`: observation wrapping details
- `test_surveyed_only_is_the_deliberate_filter`: observation wrapping details
- `test_the_wire_form_says_it_is_retrieved_without_being_read`: observation wrapping details
- `test_the_floor_is_the_same_floor_market_analysis_uses`: distribution and caution details
- `test_below_the_floor_the_listings_are_shown_and_the_distribution_is_withheld`: distribution and caution details
- `test_at_the_floor_a_distribution_is_reported`: distribution and caution details
- `test_finding_nothing_is_reported_as_a_failed_search_not_as_a_market`: distribution and caution details
- `test_the_provenance_caution_comes_first_and_names_the_provider_and_the_date`: distribution and caution details
- `test_the_distribution_payload_matches_market_analysis_field_for_field`: distribution and caution details
- `test_a_foreign_currency_is_excluded_and_counted_never_converted`: distribution and caution details
- `test_the_configured_currency_wins_over_the_mere_majority`: distribution and caution details
- `test_an_off_topic_listing_is_set_aside_with_its_score`: relevance scoring
- `test_when_nothing_matches_the_vocabulary_everything_is_kept_and_flagged`: relevance scoring
- `test_relevance_scores_what_it_found`: relevance scoring
- `test_nothing_is_ever_silently_dropped`: relevance scoring
- `test_a_row_with_no_readable_price_is_reported_rather_than_hidden`: relevance scoring
- `test_the_result_is_json_safe`: relevance scoring
- `test_the_first_call_is_never_delayed`: throttle helper
- `test_a_second_call_waits_out_the_interval`: throttle helper
- `test_a_zero_interval_turns_the_throttle_off_entirely`: throttle helper
- `test_the_throttle_cannot_eat_a_deadline`: throttle helper
- `test_keys_do_not_throttle_each_other`: throttle helper
- `test_the_log_fence_is_symmetric_in_ratio`: helpers
- `test_utc_now_iso_is_a_timestamp_somebody_can_read`: helpers

`test_market_research_providers.py`

- `test_the_master_switch_alone_leaves_market_research_off`: flag, provider selection and cost declarations
- `test_probing_a_dormant_capability_raises_nothing_and_names_every_setting`: flag, provider selection and cost declarations
- `test_calling_a_disabled_capability_names_the_variable_to_set`: flag, provider selection and cost declarations
- `test_disabled_beats_a_bad_brief`: flag, provider selection and cost declarations
- `test_enabled_with_nothing_configured_names_all_three_options`: flag, provider selection and cost declarations
- `test_an_explicit_provider_is_never_silently_swapped`: flag, provider selection and cost declarations
- `test_an_unknown_provider_id_lists_the_real_ones`: flag, provider selection and cost declarations
- `test_an_image_provider_cannot_be_pointed_at_market_research`: flag, provider selection and cost declarations
- `test_importing_the_package_loads_no_provider_and_no_service_module`: flag, provider selection and cost declarations
- `test_every_market_research_provider_declares_a_labelled_cost`: flag, provider selection and cost declarations
- `test_auto_prefers_the_provider_that_costs_nothing_and_discloses_nothing`: flag, provider selection and cost declarations
- `test_a_hosted_search_returns_comparable_products_with_their_provenance`: hosted search pipeline details
- `test_the_hosted_pipeline_reads_an_indian_grouped_price_correctly`: hosted search pipeline details
- `test_the_hosted_pipeline_deduplicates_across_campaign_parameters`: hosted search pipeline details
- `test_the_hosted_pipeline_sets_aside_the_phone_case`: hosted search pipeline details
- `test_a_hosted_result_still_refuses_to_be_mistaken_for_survey_evidence`: hosted search pipeline details
- `test_a_brief_with_no_facets_costs_one_query_not_three`: hosted search pipeline details
- `test_the_query_budget_is_split_across_queries_rather_than_multiplied`: hosted search pipeline details
- `test_pagination_stops_when_the_budget_is_reached`: hosted search pipeline details
- `test_an_empty_market_is_not_an_error`: hosted search pipeline details
- `test_a_missing_result_key_with_a_message_is_a_failure_not_an_empty_market`: hosted search pipeline details
- `test_every_hosted_failure_is_typed_and_says_what_to_do`: provider error and second-vendor variants
- `test_rate_limiting_carries_the_retry_hint`: provider error and second-vendor variants
- `test_a_timeout_is_typed_and_suggests_the_queue`: provider error and second-vendor variants
- `test_an_unreachable_host_never_escapes_as_a_requests_error`: provider error and second-vendor variants
- `test_a_200_that_is_not_json_is_refused`: provider error and second-vendor variants
- `test_the_second_vendor_answers_the_same_question`: provider error and second-vendor variants
- `test_a_200_carrying_an_error_string_is_not_an_empty_market`: provider error and second-vendor variants
- `test_the_second_vendor_reports_no_results_without_complaining`: provider error and second-vendor variants
- `test_the_offline_provider_answers_the_whole_capability_from_a_file`: offline catalogue details
- `test_a_catalogue_row_is_stamped_with_the_date_the_catalogue_claims`: offline catalogue details
- `test_a_row_without_a_url_still_gets_a_distinct_citable_source`: offline catalogue details
- `test_the_offline_provider_reads_jsonl_too`: offline catalogue details
- `test_a_missing_catalogue_is_a_configuration_problem_with_the_variable_named`: offline catalogue details
- `test_a_directory_is_not_a_catalogue`: offline catalogue details
- `test_a_catalogue_with_no_header_says_which_columns_it_wants`: offline catalogue details
- `test_the_offline_provider_needs_nothing_installed`: offline catalogue details
- `test_a_result_from_the_edge_device_merges_into_market_analysis_unchanged`: offline catalogue details

`test_model_artifact_download.py`

- `test_the_two_trace_models_are_pinned_to_the_published_exports`: pin table meta checks
- `test_the_web_runtime_binaries_are_listed_as_one_artifact_beside_the_models`: pin table meta checks
- `test_an_image_row_that_is_incomplete_cannot_be_published`: pin table meta checks
- `test_the_switch_is_a_setting_that_defaults_to_on_and_the_store_falls_back`: settings plumbing
- `test_the_environment_can_turn_the_switch_off`: settings plumbing
- `test_while_dark_the_listing_has_no_image_model`: listing display
- `test_switched_on_the_image_model_is_listed_with_its_gates`: listing display
- `test_the_speech_route_never_lists_an_image_model`: listing display
- `test_a_head_reports_length_and_digest_without_the_body`: HEAD variant

`test_paid_ai_allowance.py`

- `test_the_refusal_says_when_to_try_again`: refusal wording
- `test_one_reader_spending_their_allowance_leaves_another_reader_able_to_ask`: not-charged paths
- `test_a_question_refused_before_any_spend_is_not_counted`: not-charged paths
- `test_measurement_has_a_portal_wide_ceiling`: same ceiling rule as test 4

`test_provision_model_artifacts.py`

- `test_the_plan_is_every_pinned_image_file_except_the_withheld_denoiser`: plan details
- `test_the_store_root_follows_the_api_and_a_missing_one_is_pinned`: plan details
- `test_a_second_run_skips_every_file_whose_digest_matches`: skip and refetch variants
- `test_a_file_with_the_right_length_and_the_wrong_bytes_is_fetched_again`: skip and refetch variants
- `test_a_wanted_file_without_a_download_address_is_refused`: input validation of the download list
- `test_download_lines_must_name_a_model_key_and_an_https_address`: input validation of the download list
- `test_the_command_line_plans_then_installs_and_exits_1_on_a_mismatch`: command-line plumbing
- `test_the_release_deploy_turns_the_models_on_and_provisions_their_files_before_the_switch`: source-text check of the release deploy

`test_stage_assist.py`

- `test_the_registry_with_its_new_declarations_is_sound`: registry declarations
- `test_each_row_type_numbers_itself_as_the_owner_decided`: registry declarations
- `test_the_counts_replace_the_typed_boxes`: registry declarations
- `test_attendance_is_a_hidden_tick_list_and_not_a_box`: registry declarations
- `test_the_venue_location_is_a_standard_field`: registry declarations
- `test_planned_follow_ups_hold_dates_and_never_an_outcome`: registry declarations
- `test_the_clients_are_told_every_behaviour`: registry declarations
- `test_the_next_code_follows_the_highest_one_already_used`: code numbering helpers
- `test_a_code_typed_another_way_never_collides_with_the_next`: code numbering helpers
- `test_iterations_number_within_their_own_prototype`: code numbering helpers
- `test_a_field_that_numbers_nothing_answers_none`: code numbering helpers
- `test_workshop_days_come_from_the_schedule_then_from_the_dates`: schedule and roster helpers
- `test_an_untouched_roster_reads_all_present`: schedule and roster helpers
- `test_a_typed_legacy_days_attended_stands_until_the_row_is_ticked`: schedule and roster helpers
- `test_an_empty_tick_list_survives_validation`: schedule and roster helpers
- `test_the_report_recounts_what_a_later_stage_stored`: schedule and roster helpers
- `test_a_filed_report_keeps_its_survey_figure_and_legacy_rows_keep_theirs`: schedule and roster helpers
- `test_survey_responses_add_the_sittings_to_the_rows`: schedule and roster helpers
- `test_a_certificate_finds_its_participant_by_either_key`: schedule and roster helpers
- `test_fill_the_schedule_adds_only_the_missing_days_dated_from_the_start`: suggestion contents
- `test_a_full_schedule_offers_nothing`: suggestion contents
- `test_a_prototype_is_offered_the_total_of_its_material_lines`: suggestion contents
- `test_a_cost_sheet_is_offered_the_prototype_costs_and_its_material_lines`: suggestion contents
- `test_certificates_are_offered_for_everyone_present_every_day`: suggestion contents
- `test_stage_20_is_offered_the_workshops_own_template`: suggestion contents
- `test_stage_21_ticks_are_offered_with_the_evidence`: suggestion contents
- `test_follow_ups_are_planned_as_dates_and_opened_when_due`: suggestion contents
- `test_add_months_keeps_to_the_end_of_a_short_month`: suggestion contents
- `test_the_assist_payload_carries_counts_and_days_for_display`: suggestion contents
- `test_the_report_counts_an_absence_stage_19_never_saw`: report count variants
- `test_stage_8_counts_the_sittings_and_names_nobody`: report count variants
- `test_a_workshop_with_no_roster_keeps_its_typed_total`: report count variants
- `test_planned_follow_ups_never_reach_the_report`: report count variants

`test_stt_providers.py`

- `test_the_craft_vocabulary_loads_from_its_data_file`: vocabulary loading
- `test_every_term_fits_what_a_provider_will_accept`: vocabulary loading
- `test_deepgram_gets_no_more_terms_than_its_ceilings_allow`: vocabulary loading
- `test_a_missing_vocabulary_file_costs_the_boost_and_nothing_else`: vocabulary loading
- `test_deepgram_asks_nova_3_for_multilingual_diarized_boosted_audio`: request parameters and model choice
- `test_deepgram_never_sends_both_diarize_forms`: request parameters and model choice
- `test_a_deepgram_model_override_is_honoured`: request parameters and model choice
- `test_elevenlabs_asks_scribe_v3_to_diarize_and_bias_towards_the_craft`: request parameters and model choice
- `test_scribe_v3_is_the_default_when_nothing_is_configured`: request parameters and model choice
- `test_an_explicit_elevenlabs_model_wins_over_the_upgrade`: request parameters and model choice
- `test_deepgram_paragraphs_become_labelled_speaker_turns`: speaker label formatting
- `test_deepgram_words_carry_the_speakers_when_paragraphs_do_not`: speaker label formatting
- `test_one_voice_is_not_decorated_with_a_label_that_says_nothing`: speaker label formatting
- `test_a_response_without_any_diarization_still_transcribes`: speaker label formatting
- `test_an_empty_deepgram_response_is_empty_not_broken`: speaker label formatting
- `test_elevenlabs_speaker_ids_become_the_same_labels_deepgram_produces`: speaker label formatting
- `test_a_solo_elevenlabs_recording_keeps_its_plain_transcript`: speaker label formatting
- `test_the_speaker_label_is_the_shape_the_exporter_recognises`: speaker label formatting
- `test_deepgram_retries_once_without_the_options_it_was_refused`: retry variant of test 19
- `test_the_admin_ranking_decides_who_is_asked_first`: ranking and wording
- `test_a_bad_key_everywhere_names_the_key_rather_than_the_status`: ranking and wording

`test_tier2_gates.py`

- `test_a_resumed_range_is_served_with_both_gates_armed`: variants of test 1
- `test_a_refused_consent_does_not_stand_in_front_of_an_on_device_model`: variants of test 1
- `test_an_exhausted_daily_cap_does_not_stand_in_front_of_an_on_device_model`: variants of test 1
- `test_the_tripwire_would_actually_fire`: import-graph sweeps
- `test_the_route_module_reaches_no_gate_even_through_a_lazy_import`: import-graph sweeps
- `test_no_dependency_of_the_file_route_can_reach_a_gate`: import-graph sweeps

`test_transcript_insights.py`

- `test_the_master_switch_alone_is_not_enough_and_neither_is_the_capability_switch`: flag and probe details
- `test_the_probe_covers_every_capability_including_insights`: flag and probe details
- `test_a_bad_max_characters_value_falls_back_to_the_default_with_a_note`: flag and probe details
- `test_select_sources_across_the_three_transcription_modes_and_an_edit`: prompt, parsing and translation helpers
- `test_source_hash_is_stable_and_sensitive`: prompt, parsing and translation helpers
- `test_more_than_five_lines_is_trimmed_and_fenced_json_is_accepted`: prompt, parsing and translation helpers
- `test_malformed_output_gives_an_empty_result_and_does_not_raise`: prompt, parsing and translation helpers
- `test_chunking_respects_paragraph_bounds`: prompt, parsing and translation helpers
- `test_translation_past_the_cap_is_partial`: prompt, parsing and translation helpers
- `test_english_input_is_not_needed_and_makes_no_second_call`: prompt, parsing and translation helpers
- `test_a_failed_chunk_fails_the_translation_and_the_summary_is_still_stored`: prompt, parsing and translation helpers
- `test_a_non_english_transcript_is_translated_at_the_designed_temperatures`: prompt, parsing and translation helpers
- `test_with_the_feature_off_nothing_is_queued_and_queued_jobs_are_not_drained`: queue mechanics
- `test_an_insights_job_never_fetches_from_s3`: queue mechanics
- `test_a_provider_429_retries_with_backoff`: queue mechanics
- `test_with_no_key_the_job_is_unavailable_and_spends_nothing`: queue mechanics
- `test_an_empty_transcript_completes_the_job_as_empty`: queue mechanics
- `test_regenerate_adds_a_version_supersedes_the_old_and_freezes_generated`: queue mechanics
- `test_automatic_runs_do_not_spend_an_allowance`: allowance bookkeeping and description fields
- `test_every_send_description_still_has_its_fields`: allowance bookkeeping and description fields
- `test_get_returns_the_contract_shape`: response shapes and status codes
- `test_states_queued_failed_no_transcript_and_not_generated`: response shapes and status codes
- `test_patch_limits`: response shapes and status codes
- `test_patch_without_a_current_row_is_404`: response shapes and status codes
- `test_regenerate_with_no_transcript_is_422`: response shapes and status codes
- `test_regenerate_with_a_cap_of_zero_is_429`: response shapes and status codes
- `test_the_batch_caps_at_50_and_leaves_out_unknown_ids`: batch and routing details
- `test_with_include_translation_the_batch_answers_each_id_exactly_as_the_single_read`: batch and routing details
- `test_the_batch_route_is_not_swallowed_by_the_media_id_route`: batch and routing details
- `test_the_app_registers_the_insights_router_before_media`: batch and routing details
- `test_a_workshop_tagged_file_travels_to_a_viewer_who_may_open_that_workshop`: allowed path
- `test_a_dry_run_writes_nothing`: backfill script and claim variants
- `test_execute_with_the_feature_off_exits_2`: backfill script and claim variants
- `test_execute_queues_only_eligible_media_at_priority_90_and_is_idempotent`: backfill script and claim variants
- `test_regenerate_on_an_edited_summary_claims_the_active_automatic_job`: backfill script and claim variants
- `test_regenerate_while_a_requested_job_is_active_queues_nothing_more`: backfill script and claim variants
- `test_a_declined_summary_is_not_retried`: retry and note wording
- `test_the_failed_translation_note_names_no_action_a_reader_may_not_have`: retry and note wording
- `test_a_provider_out_of_credit_holds_the_job_and_spends_nothing`: retry and note wording

`test_transcript_insights_db.py`

- `test_the_drain_filter_on_the_job_type_is_valid_sql`: SQL validity covered by test 3

`test_user_ai_keys.py`

- `test_a_designer_with_no_key_of_their_own_runs_on_the_deployments`: key and model selection variants
- `test_nothing_configured_anywhere_resolves_to_nothing`: key and model selection variants
- `test_a_claude_key_does_not_capture_transcription`: key and model selection variants
- `test_a_designer_holding_two_keys_gets_the_one_that_can_do_the_job`: key and model selection variants
- `test_a_picked_model_is_a_preference_and_not_a_restriction`: key and model selection variants
- `test_the_deployments_openai_key_can_still_transcribe`: key and model selection variants
- `test_a_model_the_catalogue_no_longer_knows_falls_back_within_the_same_key`: key and model selection variants
- `test_a_key_with_no_model_chosen_runs_the_providers_default`: key and model selection variants
- `test_no_claude_model_claims_it_can_transcribe`: catalogue meta checks
- `test_every_provider_offers_at_least_one_model_for_every_task_it_claims`: catalogue meta checks
- `test_every_providers_default_model_is_in_its_own_list_and_can_do_the_text_verbs`: catalogue meta checks
- `test_the_shape_check_catches_the_wrong_providers_key_and_admits_the_right_one`: catalogue meta checks
- `test_every_managed_provider_key_the_catalogue_names_actually_exists_in_the_settings_hub`: catalogue meta checks
- `test_the_deployments_text_verbs_run_on_gemini_and_never_fall_to_openai`: catalogue meta checks
- `test_an_operator_who_selects_openai_gets_the_cost_parity_model`: catalogue meta checks

### Parametrize lists cut down

- `test_ai_layers_on_device.py::test_a_body_that_is_not_the_device_contract_is_refused_before_any_gate`: 8 to 3 cases

### Kept

- `test_ai_chunk_decode_hardened.py`: KEEP 1: uploaded audio is decoded only by the allow-listed ffmpeg and never opened on refusal; 2 of 3 tests kept
- `test_ai_features.py`: KEEP 1: the optional AI features stay off unless both switches are set; KEEP 1: byte and pixel ceilings hold; KEEP 1: the probe never leaks a secret; 4 of 36 tests kept
- `test_ai_features_providers.py`: KEEP 1: a non-image or endless provider reply is refused; 2 of 14 tests kept
- `test_ai_layer_history.py`: KEEP 1: history is gated by the workshop, withholds unreadable text and refuses other workshops' ids; 3 of 9 tests kept
- `test_ai_layers.py`: KEEP 2: the database enforces the source pair and no update touches content or provenance; KEEP 2: layers without a model, with a double source or an over-long note are refused, never clipped; KEEP 2: acceptance is signed, never overwritten, withdrawn with history, never on a deleted layer; KEEP 1: a withheld layer loses every form of its content; KEEP 2: soft deletes, refused deletes under derived rows, duplicate registrations; KEEP 1: only the designer set writes and the list is gated by the workshop; KEEP 3: the vocabulary and the database enums agree; 19 of 75 tests kept
- `test_ai_layers_on_device.py`: KEEP 2: only the pinned models are accepted and no device layer is accepted on arrival; KEEP 1: only the designer set records a device layer; other bodies are refused before any gate; 4 of 12 tests kept
- `test_ai_provider_replies.py`: KEEP 5: provider refusals are declines and empty replies are empty; KEEP 5: a missing model falls back; KEEP 1: version, cost and badges follow the admin rule; 4 of 12 tests kept
- `test_ai_verbs.py`: KEEP 2: verbs only insert, never touch stage data or acceptance, never store empty answers; KEEP 1: impossible requests and oversized recordings are never sent to a provider; KEEP 1: a language field cannot carry an instruction; KEEP 2: translations name their source; untimed or malformed subtitles are refused; KEEP 2: the migration adds every value and column; KEEP 1: only the designer set runs a verb, after the workshop check and body validation; KEEP 1: every refused run is counted against the allowance; 17 of 66 tests kept
- `test_answer_drafts.py`: KEEP 1: every draft route is off while the flag is off; KEEP 2: drafting writes no answer, never overwrites a typed one, and a half-failed accept writes nothing; KEEP 1: strangers, non-editors and unreadable transcripts are refused; 7 of 19 tests kept
- `test_asr_model_download.py`: KEEP 2: the served model bytes always match the published digest; KEEP 5: a download resumes at the right offset; KEEP 1: no path escapes, and only workshop accounts download the model; 8 of 36 tests kept
- `test_cost_integrity.py`: KEEP 5: a mistyped subtotal is reported; KEEP 5: a correct workshop produces no warnings; 2 of 52 tests kept
- `test_market_analysis.py`: KEEP 5: the analysis joins every part and an empty workshop does not fail; 2 of 35 tests kept
- `test_market_research.py`: KEEP 2: a retrieved price is never counted as survey evidence; 2 of 52 tests kept
- `test_market_research_providers.py`: KEEP 1: market research is off on a fresh clone; KEEP 1: endless replies and enormous catalogues are refused; 3 of 41 tests kept
- `test_model_artifact_download.py`: KEEP 1: a dark image model answers exactly like an unknown id; KEEP 1: accounts outside workshops get image models and not speech; KEEP 5: a download resumes at the right offset; KEEP 1: mismatched bytes, outside paths and anonymous callers are refused; 6 of 15 tests kept
- `test_paid_ai_allowance.py`: KEEP 1: the hourly and portal-wide allowances hold, including for drafting; KEEP 1: measurement has its own allowance and queued work waits; KEEP 6: the shared allowance survives restarts and is spent once; 8 of 12 tests kept
- `test_paid_ai_allowance_db.py`: KEEP 6: the counters live in the database and survive a restart; 1 of 1 tests kept
- `test_provision_model_artifacts.py`: KEEP 2: model files are verified before they go live and a bad file stops the run; 4 of 12 tests kept
- `test_stage_assist.py`: KEEP 2: computed counts never overwrite a typed value and absences count; KEEP 2: unreadable lines are never half totalled and nothing is offered twice; KEEP 5: the assist route answers every stage and refuses an unknown one; 7 of 40 tests kept
- `test_stt_providers.py`: KEEP 5: a refused model falls back once and a second refusal fails; KEEP 5: rejected keys, throttling and outages move or defer the job and always terminate; 6 of 27 tests kept
- `test_tier2_gates.py`: KEEP 5: the on-device model download is never blocked by the dictation gates; KEEP 1: a spent allowance really refuses dictation; 2 of 8 tests kept
- `test_transcript_insights.py`: KEEP 1: insights are off by default and every route is off with the flag; KEEP 2: only verbatim quotes survive; KEEP 2: one job per transcription, and edited insights are never replaced silently; KEEP 1: withdrawn consent sends nothing; KEEP 1: requested runs spend the allowance once; KEEP 1: only the uploader or an admin edits; holders and non-readers are refused; KEEP 2: the server stamps edits and refuses stale versions; 18 of 57 tests kept
- `test_transcript_insights_db.py`: KEEP 2: versions are unique, deletes cascade, jobs run and are claimed once; 4 of 5 tests kept
- `test_user_ai_keys.py`: KEEP 5: a designer's own key is used; KEEP 1: a personal key is never used for anyone else's work; KEEP 5: a broken key or a database hiccup falls back to the deployment key; 5 of 20 tests kept

## Transcription, consent, dictation and subtitles

29 files and 523 tests before; 27 files and 164 tests after.

### Deleted files

- `test_dictation_allowance_polling.py`: caching and read batching, performance (3 tests)
- `test_transcript_translation_progress.py`: progress count display (1 tests)

### Deleted tests

`test_audio_isolation.py`

- `test_the_isolator_is_asked_with_the_key_in_a_header_and_answers_audio`: request shape
- `test_each_refusal_says_what_it_is_and_only_self_clearing_ones_hold`: refusal classification wording
- `test_the_cleaned_copy_keeps_the_file_name`: file name
- `test_a_video_or_an_already_cleaned_recording_is_left_alone`: skip variants

`test_consent_ledger.py`

- `test_the_rule_never_answers_awaiting`: covered by test 1
- `test_the_verdict_reads_as_the_consent_words`: verdict wording
- `test_a_copied_row_is_copied_once`: copy bookkeeping
- `test_the_schema_declares_the_one_store_exactly`: schema declaration meta

`test_dictation_cap_race.py`

- `test_a_provider_crash_hands_the_slot_back`: crash variant of test 2
- `test_an_uncapped_server_still_counts_every_dictation`: uncapped counting

`test_dictation_consent_and_cap.py`

- `test_the_three_stored_answers_read_back_as_themselves`: answer parsing variants
- `test_an_enum_member_reads_back_as_well_as_a_plain_string`: answer parsing variants
- `test_anything_unreadable_reads_as_no_answer_which_is_consent_by_default`: answer parsing variants
- `test_a_row_with_no_consent_column_at_all_reads_as_no_answer`: answer parsing variants
- `test_the_old_waiting_sentence_is_kept_only_to_recognise_stored_notes`: answer parsing variants
- `test_the_refusal_never_tells_a_designer_to_try_again`: refusal and send-description wording
- `test_the_two_dictation_sentences_survive_this_refactor_byte_for_byte`: refusal and send-description wording
- `test_no_verb_but_dictation_is_refused_with_a_sentence_about_dictation`: refusal and send-description wording
- `test_each_verb_names_the_service_its_route_actually_posts_to`: refusal and send-description wording
- `test_each_verb_names_the_material_it_actually_sends`: refusal and send-description wording
- `test_a_media_verb_names_every_kind_of_file_its_route_would_accept`: refusal and send-description wording
- `test_only_the_dictation_answer_claims_the_artisan_was_asked_about_recordings`: refusal and send-description wording
- `test_both_consent_states_keep_their_distinct_next_moves_for_every_verb`: refusal and send-description wording
- `test_every_verb_this_server_runs_has_a_sentence_written_for_it`: refusal and send-description wording
- `test_an_unknown_verb_is_never_described_as_dictation`: refusal and send-description wording
- `test_a_send_description_with_a_hole_in_it_is_refused_at_construction`: refusal and send-description wording
- `test_no_verbs_alternative_offers_something_this_app_cannot_do`: refusal and send-description wording
- `test_one_decision_makes_exactly_two_writes_and_names_one_row`: write detail
- `test_the_courtyard_moment_is_what_lands_on_the_workshop`: write detail
- `test_a_consent_recorded_against_the_server_is_dated_to_that_moment`: write detail
- `test_a_note_is_trimmed_to_nothing_rather_than_stored_blank`: write detail
- `test_ordinary_handset_clock_drift_is_accepted`: clock tolerance variants of test 27
- `test_a_consent_recorded_before_the_server_heard_of_it_is_always_accepted`: clock tolerance variants of test 27
- `test_a_moment_with_no_offset_is_read_as_utc_rather_than_crashing`: clock tolerance variants of test 27
- `test_a_naive_server_clock_does_not_crash_the_comparison_either`: clock tolerance variants of test 27
- `test_the_executor_has_no_writer_for_the_stage_table_either`: executor meta checks
- `test_the_writable_set_is_the_two_tables_and_nothing_else`: executor meta checks
- `test_an_update_must_name_one_row_and_a_create_must_name_none`: executor meta checks
- `test_the_three_consent_keys_reach_the_clients`: wire field details
- `test_the_consent_key_is_never_null_on_the_wire`: wire field details
- `test_the_display_name_is_not_in_the_summary_keys`: wire field details
- `test_the_workshop_header_carries_the_consent_and_not_the_name`: wire field details
- `test_a_recorded_decision_carries_both_moments`: wire field details
- `test_the_stored_default_is_not_recorded_and_never_granted`: wire field details
- `test_the_day_turns_over_at_midnight_india_time`: calendar day helpers
- `test_an_evening_in_india_is_still_today`: calendar day helpers
- `test_a_naive_clock_is_read_as_utc_rather_than_shifted_blindly`: calendar day helpers
- `test_the_day_is_a_plain_calendar_date_string`: calendar day helpers
- `test_an_uncapped_server_never_refuses_and_counts_down_from_nothing`: cap display and wording variants
- `test_a_cap_lowered_mid_day_still_refuses`: cap display and wording variants
- `test_a_cap_of_zero_gets_its_own_sentence_and_never_blames_the_designer`: cap display and wording variants
- `test_the_refusal_names_the_limit_and_when_the_allowance_returns`: cap display and wording variants
- `test_the_allowance_a_phone_caches_carries_the_day_it_belongs_to`: cap display and wording variants
- `test_an_uncapped_allowance_reports_nulls_and_not_zeroes`: cap display and wording variants
- `test_a_deployment_with_no_settings_row_is_uncapped`: settings parsing variants
- `test_null_is_uncapped_and_zero_is_a_real_setting`: settings parsing variants
- `test_a_settings_row_that_predates_the_column_is_uncapped`: settings parsing variants
- `test_a_cap_nobody_could_have_meant_leaves_the_server_uncapped`: settings parsing variants
- `test_zero_may_be_typed_and_a_negative_may_not`: settings parsing variants
- `test_an_explicit_null_is_distinguishable_from_never_mentioning_the_cap`: settings parsing variants
- `test_the_settings_route_reads_model_fields_set_for_the_cap_and_not_the_dump`: settings parsing variants
- `test_the_consent_gate_is_checked_before_the_cap`: refusal detail and not-charged paths
- `test_the_refusal_detail_is_a_sentence_and_not_a_dictionary`: refusal detail and not-charged paths
- `test_a_clip_refused_for_size_does_not_consume_an_allowance`: refusal detail and not-charged paths
- `test_an_empty_upload_does_not_consume_an_allowance`: refusal detail and not-charged paths
- `test_a_server_with_no_provider_configured_does_not_consume_an_allowance`: refusal detail and not-charged paths
- `test_the_two_hundred_carries_the_allowance_so_a_phone_need_never_be_refused_to_learn_it`: refusal detail and not-charged paths
- `test_a_counter_that_could_not_be_written_reports_the_count_it_can_stand_behind`: refusal detail and not-charged paths
- `test_the_retirement_names_the_url_that_replaced_it`: route surface and probe details
- `test_the_probe_answers_without_a_workshop_and_names_where_a_clip_goes`: route surface and probe details
- `test_a_designer_reaches_the_handler_and_then_the_database`: route surface and probe details
- `test_the_consent_route_refuses_a_decision_nobody_can_record`: route surface and probe details
- `test_the_consent_route_refuses_a_token_postgres_would_have_rejected`: route surface and probe details
- `test_the_consent_route_refuses_an_unparseable_moment`: route surface and probe details
- `test_the_consent_route_is_not_patch`: route surface and probe details
- `test_the_retired_url_refuses_every_caller_identically`: route surface and probe details
- `test_the_capability_probe_is_answered_by_its_own_route_and_never_by_the_wildcard`: route surface and probe details
- `test_the_probe_never_answers_404_for_a_rank`: route surface and probe details
- `test_the_probe_is_answered_by_its_own_route_on_the_whole_api`: route surface and probe details
- `test_the_retired_url_is_still_retired_on_the_whole_api`: route surface and probe details
- `test_a_design_workshop_upload_names_its_workshop_in_the_columns_it_already_sends`: tag reading and sentence variants
- `test_the_tag_is_read_whatever_case_a_client_spelled_it_in`: tag reading and sentence variants
- `test_a_recording_that_belongs_to_no_design_workshop_is_left_alone`: tag reading and sentence variants
- `test_an_unanswered_workshop_sends_because_consent_is_assumed_by_default`: tag reading and sentence variants
- `test_a_refused_recording_says_the_audio_is_still_kept`: tag reading and sentence variants
- `test_a_refusal_on_record_gets_the_other_sentence_and_never_says_ask_again`: tag reading and sentence variants
- `test_a_granted_workshop_may_send_and_carries_no_sentence`: tag reading and sentence variants
- `test_a_verdict_cannot_refuse_without_a_sentence_to_show`: tag reading and sentence variants
- `test_the_recording_refusal_never_mentions_dictation_or_typing_the_words_in`: tag reading and sentence variants
- `test_a_transcript_on_its_way_to_openai_names_openai_and_not_the_transcription_service`: tag reading and sentence variants
- `test_a_measurement_job_is_not_touched_by_the_consent_gate`: response field details
- `test_a_dictation_answers_with_the_kept_clips_media_id`: response field details
- `test_a_dictation_nobody_heard_answers_with_no_media_id`: response field details
- `test_nothing_is_kept_for_a_clip_with_no_words`: response field details

`test_dictation_interview_consent.py`

- `test_the_workshops_linked_artisans_still_count`: allowed path
- `test_split_ids_drops_blanks_and_repeats`: helper
- `test_the_dictate_route_asks_about_the_interview_and_the_picked_artisans`: wiring check

`test_media_transcribe_choice.py`

- `test_the_sound_is_taken_out_of_a_video_with_the_picture_dropped`: audio extraction details
- `test_a_video_without_sound_leaves_no_file_behind`: audio extraction details
- `test_real_ffmpeg_extracts_the_sound_of_a_real_video`: audio extraction details
- `test_a_video_reaches_the_provider_as_its_sound_only`: audio extraction details
- `test_audio_is_sent_as_it_was_recorded`: audio extraction details
- `test_the_box_and_the_admin_switches_decide_together`: switch combinations
- `test_an_auto_switch_queues_a_file_whose_box_was_left_off`: switch combinations
- `test_an_image_upload_is_left_alone`: switch combinations
- `test_the_admin_switches_ship_off_and_save_what_was_asked`: settings defaults and estimate arithmetic
- `test_the_backfill_switch_needs_the_estimate_confirmed`: settings defaults and estimate arithmetic
- `test_the_estimate_counts_hours_and_cost`: settings defaults and estimate arithmetic

`test_odia_script.py`

- `test_every_mapped_code_point_is_an_assigned_odia_character`: mapping table internals
- `test_the_parallel_blocks_map_by_offset`: mapping table internals
- `test_other_scripts_and_punctuation_stay`: mapping table internals
- `test_positions_follow_length_changes`: mapping table internals
- `test_odia_codes`: mapping table internals
- `test_other_codes`: mapping table internals

`test_odia_script_backfill_db.py`

- `test_the_script_imports_no_service_or_transcription_module`: import hygiene

`test_odia_store.py`

- `test_the_odia_hint_or_detection_converts`: hint variant

`test_one_consent_store_sends.py`

- `test_a_recording_with_no_workshop_and_no_row_is_sent_as_before`: allowed paths
- `test_a_granted_recording_row_alone_lets_it_go`: allowed paths
- `test_an_unanswered_artisan_is_sent_and_their_refusal_stops_it`: allowed paths
- `test_artisans_who_never_answered_are_sent_unless_someone_refused`: allowed paths
- `test_a_workshop_with_no_answer_is_sent_unless_a_linked_artisan_refused`: allowed paths
- `test_a_granted_workshop_with_unanswered_artisans_is_sent_and_not_over_a_refusal`: allowed paths
- `test_a_workshop_refusal_still_reads_as_it_always_has`: allowed paths
- `test_a_withdrawn_consent_stops_a_draft_from_a_recording`: draft and subtitle variants covered elsewhere
- `test_a_withdrawn_consent_stops_a_draft_from_pasted_text`: draft and subtitle variants covered elsewhere
- `test_a_refusal_for_the_recording_stops_its_draft`: draft and subtitle variants covered elsewhere
- `test_a_linked_artisans_refusal_stops_a_draft_from_pasted_text`: draft and subtitle variants covered elsewhere
- `test_an_artisan_refusal_stops_subtitles_of_a_stage_clip`: draft and subtitle variants covered elsewhere

`test_search_embedding_consent.py`

- `test_the_three_kinds_of_peoples_words_are_the_gated_ones`: vocabulary meta
- `test_consent_given_later_is_picked_up_by_itself`: allowed path
- `test_the_real_questions_read_the_one_consent_store`: wiring check

`test_subtitles.py`

- `test_a_timing_that_is_not_a_real_number_of_seconds_is_refused`: cue validation variants
- `test_a_cue_with_no_words_is_refused_rather_than_stored`: cue validation variants
- `test_a_stored_cue_that_is_not_an_object_is_refused_with_the_next_move`: cue validation variants
- `test_scribe_style_words_are_joined_into_readable_cues`: cue splitting heuristics
- `test_a_pause_breaks_a_cue_rather_than_leaving_a_caption_over_a_silence`: cue splitting heuristics
- `test_a_speaker_change_always_breaks_a_cue`: cue splitting heuristics
- `test_a_deepgram_style_sentence_that_runs_too_long_is_split`: cue splitting heuristics
- `test_a_split_ends_exactly_where_the_source_ended`: cue splitting heuristics
- `test_a_flash_of_text_is_extended_but_never_over_the_next_cue`: cue splitting heuristics
- `test_the_stretch_rule_measures_its_ceiling_against_the_cue_that_really_follows`: cue splitting heuristics
- `test_one_unbreakable_word_over_the_ceiling_is_left_whole`: cue splitting heuristics
- `test_every_piece_a_proportional_split_makes_says_its_timings_are_estimated`: estimated-timing flags
- `test_a_cue_whose_boundaries_came_from_the_provider_is_never_marked_estimated`: estimated-timing flags
- `test_stretching_a_flash_of_text_does_not_make_a_cue_estimated`: estimated-timing flags
- `test_the_payload_counts_estimated_cues_and_carries_the_flag_back`: estimated-timing flags
- `test_the_webvtt_file_says_how_many_of_its_timings_were_estimated`: estimated-timing flags
- `test_over_ceilings_is_the_one_definition_of_too_long_and_too_wide`: estimated-timing flags
- `test_the_payload_names_its_own_shape_and_survives_a_round_trip`: payload shape
- `test_an_undetected_language_stays_null_and_never_becomes_english`: payload shape
- `test_a_payload_that_is_not_a_cue_list_is_refused`: payload shape
- `test_a_bare_list_is_accepted_because_a_device_runner_may_not_have_wrapped_it`: payload shape
- `test_subrip_numbers_its_cues_from_one_and_uses_a_comma`: format details
- `test_an_hour_long_recording_still_formats_its_hours`: format details
- `test_a_millisecond_is_rounded_and_not_truncated`: format details
- `test_the_speaker_label_is_off_by_default_and_available_in_both_formats`: speaker label details
- `test_the_webvtt_file_says_the_labels_were_guessed_and_the_subrip_cannot`: speaker label details
- `test_the_unlabelled_files_are_byte_for_byte_what_they_always_were`: speaker label details
- `test_a_providers_speaker_id_becomes_a_label_a_person_can_read`: speaker label details
- `test_speakers_are_numbered_by_first_appearance_and_not_by_the_providers_own_id`: speaker label details
- `test_first_appearance_means_first_in_time_and_not_first_in_the_list`: speaker label details
- `test_one_voice_carries_no_label_at_all`: speaker label details
- `test_an_undiarized_response_is_not_a_recording_with_one_speaker`: speaker label details
- `test_the_plain_reading_uses_the_speaker_shape_the_report_already_parses`: speaker label details
- `test_an_undiarized_recording_reads_as_one_passage`: speaker label details

`test_transcribe_only.py`

- `test_translation_is_on_only_for_transcribe_and_translate`: mode plumbing and allowed paths
- `test_saving_the_choice_writes_the_existing_mode_column`: mode plumbing and allowed paths
- `test_an_automatic_translation_still_queues_while_translate_is_on`: mode plumbing and allowed paths
- `test_a_person_asked_summary_still_runs_while_transcribe_only`: mode plumbing and allowed paths
- `test_an_automatic_translation_runs_as_before_while_translate_is_on`: mode plumbing and allowed paths
- `test_an_unrelated_switch_leaves_the_choice_alone`: mode plumbing and allowed paths
- `test_a_video_is_sized_at_a_video_rate_not_an_audio_one`: estimate arithmetic
- `test_a_stored_duration_beats_any_size_guess`: estimate arithmetic
- `test_the_candidates_query_reads_every_stored_duration_and_the_media_type`: estimate arithmetic
- `test_the_estimate_leaves_out_translation_while_transcribe_only`: estimate arithmetic
- `test_collect_marks_candidates_by_the_switch`: estimate arithmetic
- `test_the_retranscribe_estimate_follows_the_switch`: estimate arithmetic
- `test_the_sweep_says_transcribe_only_instead_of_queueing`: estimate arithmetic
- `test_a_turn_without_english_reads_not_translated_never_translating`: notice display and variant of test 8
- `test_the_neutral_notice_shows_only_while_english_is_missing`: notice display and variant of test 8
- `test_turns_read_not_translated_whenever_no_translation_is_coming`: notice display and variant of test 8
- `test_the_general_settings_route_audits_a_mode_change_and_stops_queued_translations`: notice display and variant of test 8

`test_transcript_contract.py`

- `test_the_examples_carry_every_field_their_type_names`: example field checks
- `test_timestamps`: example field checks
- `test_lengths`: example field checks
- `test_the_example_offsets_point_at_their_words`: example field checks
- `test_the_copy_fixtures_byte_for_byte`: copy fixtures and wording
- `test_the_subtitle_fixtures_byte_for_byte`: copy fixtures and wording
- `test_the_strings_are_complete_sentences_with_no_gap_admissions`: copy fixtures and wording
- `test_the_pasted_english_fixtures_byte_for_byte`: copy fixtures and wording
- `test_the_declined_notice_for_others_names_no_provider`: copy fixtures and wording
- `test_speaker_colours`: colours
- `test_the_palette_has_a_light_and_dark_colour_for_every_key`: colours
- `test_the_example_colour_keys_follow_the_rule`: colours
- `test_the_preview_fixtures`: preview fixtures
- `test_a_legacy_preview_has_no_transcript_prefix_or_markdown`: preview fixtures

`test_transcript_db.py`

- `test_a_transcript_made_before_the_pipeline_gets_its_turns_on_first_read`: translation queue and display variants
- `test_the_routes_answer_the_contract_shapes`: translation queue and display variants
- `test_opening_or_exporting_an_old_transcript_queues_its_translation_once`: translation queue and display variants
- `test_a_declined_translation_is_marked_and_the_running_job_queues_no_second_one`: translation queue and display variants
- `test_declined_english_shows_by_role_and_a_person_adds_it_whole_or_per_turn`: translation queue and display variants
- `test_a_recording_declined_before_the_marker_reads_declined_from_its_job`: translation queue and display variants
- `test_no_speech_reads_finished_and_a_failed_job_outranks_a_stale_queued`: translation queue and display variants
- `test_the_sweep_counts_then_queues_once_and_prints_no_words`: translation queue and display variants
- `test_transcribe_only_reads_ready_queues_nothing_and_people_still_add_english`: translation queue and display variants
- `test_an_old_transcript_under_transcribe_only_queues_nothing_and_turning_it_back_on_is_not_retroactive`: translation queue and display variants
- `test_the_settings_route_switches_transcribe_only_and_stands_down_queued_automatic_translations`: translation queue and display variants

`test_transcript_export.py`

- `test_turn_rows_have_speaker_times_and_english`: row fields, filters and names
- `test_filters_parse_and_narrow`: row fields, filters and names
- `test_the_bundle_names_follow_the_naming_grammar`: row fields, filters and names
- `test_a_recording_row_carries_english_a_person_pasted_whole`: row fields, filters and names

`test_transcript_export_db.py`

- `test_a_batch_costs_the_same_reads_for_two_recordings_or_ten`: read counts, performance

`test_transcript_pipeline.py`

- `test_scribe_is_billed_at_the_pay_as_you_go_rate_and_keeps_its_words`: provider request and parsing details
- `test_the_adapter_asks_for_scribe_v3_with_the_recordings_key_terms`: provider request and parsing details
- `test_a_scribe_v3_reply_keeps_its_words_speakers_timings_and_language`: provider request and parsing details
- `test_the_badge_names_the_model_that_made_each_version`: provider request and parsing details
- `test_scribe_words_become_speaker_turns_with_timings_offsets_and_unsure_spans`: provider request and parsing details
- `test_a_long_monologue_splits_only_at_a_pause`: provider request and parsing details
- `test_turns_without_words_come_from_segments_or_paragraphs`: provider request and parsing details
- `test_language_codes_read_as_the_portals_short_codes`: provider request and parsing details
- `test_key_terms_put_the_most_specific_first_and_stop_at_one_thousand`: provider request and parsing details
- `test_scribe_v3_is_sent_up_to_one_thousand_key_terms`: provider request and parsing details
- `test_one_pass_translates_turn_by_turn_keyed_by_id_and_keeps_english_as_it_is`: translation helpers
- `test_a_turn_left_out_is_asked_for_again_once_on_its_own`: translation helpers
- `test_speech_the_model_marks_unclear_is_translated_not_failed`: translation helpers
- `test_a_partly_unclear_turn_is_kept_and_a_bare_summary_still_is_not`: translation helpers
- `test_digits_from_any_script_are_read_as_ascii_numbers`: translation helpers
- `test_long_transcripts_split_on_turn_boundaries_and_gloss_a_term_once`: translation helpers
- `test_copies_quote_every_english_line_and_never_repeat_english`: copy and document formatting
- `test_subtitles_never_carry_a_cue_arrow_or_an_empty_cue`: copy and document formatting
- `test_the_docx_is_a_word_package_with_every_turn`: copy and document formatting
- `test_an_answer_that_cannot_point_at_the_transcript_says_it_is_not_covered`: display states and helpers
- `test_the_six_states`: display states and helpers
- `test_a_recording_with_no_speech_is_finished_and_asks_for_nothing`: display states and helpers
- `test_a_failed_job_outranks_a_stale_queued_on_the_recording`: display states and helpers
- `test_glossary_terms_are_only_what_was_heard_and_link_to_the_master_list`: display states and helpers
- `test_a_quote_card_clip_is_padded_and_clamped`: display states and helpers
- `test_the_backfill_estimate_drops_the_key_term_rate_without_a_vocabulary`: backfill, notice and pasted-English helpers
- `test_the_backfill_goes_oldest_first_inside_the_budget`: backfill, notice and pasted-English helpers
- `test_each_speaker_gets_a_few_seconds_of_their_longest_turn_to_be_heard_by`: backfill, notice and pasted-English helpers
- `test_ensure_version_queues_the_translation_only_when_it_makes_the_version`: backfill, notice and pasted-English helpers
- `test_declined_is_the_versions_marker_or_an_old_jobs_declined_sentence`: backfill, notice and pasted-English helpers
- `test_the_english_notice_by_role_and_when_it_goes_away`: backfill, notice and pasted-English helpers
- `test_pasted_english_splits_on_blank_lines`: backfill, notice and pasted-English helpers
- `test_a_declined_turn_never_reads_translating`: backfill, notice and pasted-English helpers
- `test_the_sweep_buckets_in_order`: backfill, notice and pasted-English helpers
- `test_the_pasted_english_follows_the_turns_in_every_copy_and_document`: backfill, notice and pasted-English helpers

`test_transcript_read_only.py`

- `test_the_uploader_may_change_it`: allowed path
- `test_the_wording_is_the_web_held_post_note`: wording

`test_transcript_scope_unified.py`

- `test_everyone_sees_everything_when_unscoped`: allowed and bookkeeping paths
- `test_transcript_scope_carries_scoped_grants`: allowed and bookkeeping paths
- `test_readable_ids_skip_removed_files`: allowed and bookkeeping paths

`test_transcription_parity.py`

- `test_the_package_imports_no_portal_code`: import hygiene

`test_transcription_service.py`

- `test_muse_sends_the_documented_request`: Muse adapter details
- `test_muse_one_voice_keeps_the_plain_transcript`: Muse adapter details
- `test_muse_errors_map_to_typed_failures`: Muse adapter details
- `test_muse_retries_a_500_once_then_fails`: Muse adapter details
- `test_muse_is_disabled_by_default_and_last_in_the_default_order`: Muse adapter details
- `test_deepgram_paragraph_segments_carry_timings`: segment formatting
- `test_elevenlabs_word_segments_group_by_voice`: segment formatting
- `test_a_cooling_provider_is_skipped_without_a_call`: cooldown, billing and part-size details
- `test_scribe_is_billed_for_key_terms_only_when_they_are_sent`: cooldown, billing and part-size details
- `test_a_spend_cap_buys_fewer_minutes_when_key_terms_are_sent`: cooldown, billing and part-size details
- `test_an_empty_answer_is_kept_but_the_next_provider_still_gets_a_turn`: cooldown, billing and part-size details
- `test_cooldown_honours_retry_after_doubles_caps_and_only_jitters_upwards`: cooldown, billing and part-size details
- `test_parts_cut_at_a_silence_inside_the_window_and_stay_under_ten_minutes`: cooldown, billing and part-size details
- `test_whisper_over_its_ceiling_goes_in_parts_and_under_it_whole`: cooldown, billing and part-size details
- `test_the_window_applies_once_unpaused_and_wraps_midnight`: window, cache key and outcome shape
- `test_same_bytes_same_options_share_one_cache_key`: window, cache key and outcome shape
- `test_outcome_dict_keeps_the_shape_clients_read`: window, cache key and outcome shape

`test_transcription_service_portal.py`

- `test_unpaused_and_inside_the_window_transcription_is_selected`: allowed paths, wording and ranking details
- `test_the_paused_answer_is_a_calm_unavailable`: allowed paths, wording and ranking details
- `test_muse_is_off_by_default_even_with_a_key`: allowed paths, wording and ranking details
- `test_an_older_client_may_save_a_ranking_without_muse`: allowed paths, wording and ranking details
- `test_the_catalogue_names_muse_for_both_clients`: allowed paths, wording and ranking details
- `test_a_job_throttled_three_times_by_one_provider_skips_it`: allowed paths, wording and ranking details
- `test_the_spoken_language_is_never_read_from_the_state_or_place`: allowed paths, wording and ranking details
- `test_the_consent_backfill_grants_once_and_then_finds_nothing`: one-off backfill

`test_transcription_workdir.py`

- `test_the_directory_is_created_where_configured`: directory placement
- `test_the_default_lives_under_the_app_or_falls_back`: directory placement
- `test_the_worker_start_sweeps`: directory placement
- `test_parts_are_cut_in_the_working_directory`: directory placement
- `test_a_download_lands_in_the_working_directory`: directory placement
- `test_a_size_refused_by_head_creates_nothing`: cleanup variants
- `test_a_failed_transfer_removes_its_file`: cleanup variants
- `test_a_refusal_mid_stream_removes_its_file`: cleanup variants
- `test_an_interrupt_removes_its_file`: cleanup variants
- `test_a_close_that_fails_removes_its_file`: cleanup variants
- `test_a_cancelled_caller_leaves_nothing_behind`: cleanup variants
- `test_an_uncancelled_async_download_is_the_callers`: cleanup variants

`test_usage_consent.py`

- `test_a_grant_records_the_circumstance_and_the_text_and_not_only_the_answer`: record field details
- `test_the_column_name_is_the_one_the_recorder_reads_off_the_row`: record field details
- `test_an_unrecognised_notice_version_is_stored_verbatim_rather_than_refused`: record field details
- `test_a_new_notice_version_asks_again_without_reclassifying_the_stored_answer`: record field details
- `test_the_notice_is_ungated_and_carries_what_a_person_must_be_told`: notice contents
- `test_every_read_route_in_this_module_is_named_in_the_notice`: notice contents
- `test_recording_an_answer_needs_no_permission_and_drops_the_cached_identity`: route plumbing
- `test_the_withdraw_route_supplies_its_own_basis_and_reports_what_it_deleted`: route plumbing
- `test_an_answer_nobody_can_record_is_a_422_naming_the_alternatives`: route plumbing
- `test_the_sign_in_gate_reports_on_both_credential_paths_at_the_point_they_join`: gate wiring variants
- `test_the_sign_in_gate_admits_rather_than_refuses_so_the_answer_can_be_given`: gate wiring variants
- `test_a_consented_account_signs_in_with_the_gate_closed`: gate wiring variants

`test_workshop_audio.py`

- `test_a_stage_clip_whose_box_was_left_unticked_is_not_queued`: queue and listing variants
- `test_a_clip_whose_job_died_before_the_provider_answered_is_re_queued`: queue and listing variants
- `test_a_queued_clip_that_really_does_have_a_live_job_is_still_left_alone`: queue and listing variants
- `test_the_transcript_comes_back_onto_the_stage`: queue and listing variants
- `test_the_transcripts_listing_shows_what_the_report_would_include`: queue and listing variants
- `test_a_workshop_with_no_audio_lists_nothing`: queue and listing variants
- `test_the_ocr_route_503s_cleanly_with_no_provider`: route surface details
- `test_a_pdf_is_not_an_identity_card_photograph`: route surface details
- `test_an_empty_dictation_is_refused`: route surface details
- `test_the_id_less_dictation_url_is_retired_against_a_real_server`: route surface details
- `test_the_capability_probe_answers_on_the_mounted_application`: route surface details
- `test_the_identity_card_probe_answers_200_rather_than_405`: route surface details
- `test_a_workshop_with_no_answer_has_its_recording_queued_by_default`: consent variants covered by the kept tests
- `test_a_body_that_asks_for_nothing_queues_nothing`: consent variants covered by the kept tests
- `test_a_recording_that_is_not_workshop_material_is_still_transcribed`: consent variants covered by the kept tests
- `test_a_tag_naming_a_workshop_that_does_not_exist_holds_no_refusal`: consent variants covered by the kept tests
- `test_a_stage_clip_with_no_tag_is_still_gated_by_the_path_it_arrived_on`: consent variants covered by the kept tests
- `test_recording_the_answer_later_lets_it_through_on_the_next_save`: consent variants covered by the kept tests
- `test_a_clip_no_stage_names_and_no_tag_is_still_transcribable`: consent variants covered by the kept tests
- `test_recording_a_grant_does_not_cancel_the_workshops_own_transcriptions`: consent variants covered by the kept tests

`test_workshop_transcripts.py`

- `test_the_fixture_number_really_does_satisfy_verhoeff`: digit mining variants
- `test_the_card_grouping_is_normalised_away`: digit mining variants
- `test_a_number_starting_zero_or_one_is_rejected`: digit mining variants
- `test_a_longer_digit_run_is_not_mined_for_twelve_digit_windows`: digit mining variants
- `test_a_grouped_vid_does_not_yield_its_own_first_twelve_digits`: digit mining variants
- `test_devanagari_digits_are_not_accepted`: digit mining variants
- `test_duplicate_readings_are_offered_once`: digit mining variants
- `test_confidence_never_reaches_certainty`: digit mining variants
- `test_a_prose_reply_is_still_mined_for_a_valid_number`: digit mining variants
- `test_pehchan_candidates_are_normalised_and_shape_checked`: digit mining variants
- `test_the_enable_variable_is_one_of_the_documented_ones`: flag parsing
- `test_a_malformed_flag_falls_back_instead_of_raising`: flag parsing
- `test_no_provider_is_available_while_the_feature_is_off`: flag parsing
- `test_speakers_are_counted_from_the_labels`: annexure formatting
- `test_the_first_line_is_speech_and_not_the_label`: annexure formatting
- `test_duration_reads_as_a_length_and_a_missing_one_reads_as_nothing`: annexure formatting
- `test_a_speaker_label_becomes_a_bold_run_not_asterisks`: annexure formatting
- `test_an_item_is_titled_after_the_field_it_was_recorded_into`: annexure formatting
- `test_the_annexure_builds_blocks_from_a_media_set`: annexure formatting
- `test_a_provider_that_was_never_configured_reads_as_stalled_and_not_as_pending`: annexure status and discovery variants
- `test_both_classes_are_counted_separately_in_one_sentence`: annexure status and discovery variants
- `test_the_annexure_warning_reads_the_same_status_vocabulary_as_the_enqueuer`: annexure status and discovery variants
- `test_no_transcripts_means_no_annexure_at_all`: annexure status and discovery variants
- `test_transcripts_ride_on_the_workshop_data_and_read_back`: annexure status and discovery variants
- `test_a_report_with_nothing_printable_is_the_report_it_was_before_this_branch`: annexure status and discovery variants
- `test_the_request_overrides_the_saved_setting`: annexure status and discovery variants
- `test_audio_fields_are_discovered_from_the_registry_not_a_list`: annexure status and discovery variants
- `test_only_audio_fields_are_followed`: annexure status and discovery variants
- `test_a_transcript_with_speaker_turns_carries_the_caution_above_its_text`: caution wording
- `test_the_caution_says_a_machine_decided_the_labels_and_names_the_two_ways_it_is_wrong`: caution wording
- `test_a_recording_with_no_speaker_labels_gets_no_caution`: caution wording
- `test_the_lead_no_longer_promises_that_the_labels_are_roles`: caution wording
- `test_the_speaker_count_column_says_whose_count_it_is`: caution wording

### Parametrize lists cut down

- `test_consent_ledger.py::test_a_row_that_says_nothing_is_refused`: 6 to 3 cases

### Kept

- `test_audio_isolation.py`: KEEP 1: voice isolation ships off and sends nothing while off; KEEP 2: one job, and the cleaned copy is stored beside the original; KEEP 1: a refused consent sends nothing; 4 of 8 tests kept
- `test_consent_ledger.py`: KEEP 1: the consent rule: default, refusals, later grants and the recording's own answer; KEEP 2: simultaneous answers are both kept and an empty row is refused; KEEP 2: the migration is additive and safe to rerun; 7 of 11 tests kept
- `test_dictation_cap_race.py`: KEEP 1: concurrent dictations at the last slot reach the provider once and failed ones hand the slot back; 2 of 4 tests kept
- `test_dictation_consent_and_cap.py`: KEEP 1: only a refusal stops dictation; unanswered and consented workshops send; KEEP 2: a consent decision writes only its own columns, signed, dated honestly, never into stage data; KEEP 2: the vocabulary matches the enum; the log outlives accounts; the migration is additive; KEEP 1: the daily cap refuses once reached and every provider call is counted; KEEP 1: revoked or unreadable consent sends nothing, re-read before any byte is fetched; KEEP 1: the retired id-less route transcribes and charges nothing; KEEP 1: only the designer set records consent or spends a dictation; KEEP 2: a heard clip is kept with its words, and words survive a failed store; 22 of 106 tests kept
- `test_dictation_interview_consent.py`: KEEP 1: artisans not linked or not saved refuse the dictation; KEEP 1: agreed and unanswered participants are sent; 3 of 6 tests kept
- `test_media_transcribe_choice.py`: KEEP 1: a video with no readable sound is never sent; KEEP 2: no job nobody asked for, and the choice is stored on the row; KEEP 1: the backfill needs confirmation, its switch and an unpaused service; KEEP 6: ffmpeg reads one local file within caps and never a remote address; 8 of 19 tests kept
- `test_odia_script.py`: KEEP 2: Odia transcripts are converted exactly, idempotently and only for Odia; 4 of 10 tests kept
- `test_odia_script_backfill_db.py`: KEEP 2: the backfill counts first and converts only Odia; 1 of 2 tests kept
- `test_odia_store.py`: KEEP 2: detected Odia is stored converted and other languages are never touched; 2 of 3 tests kept
- `test_one_consent_store_sends.py`: KEEP 1: recording, artisan, participant and workshop refusals each stop a send; KEEP 1: every send kind asks the same consent rule; KEEP 1: the artisan consent route writes the row and refuses strangers; KEEP 1: an unreadable consent store refuses; 14 of 26 tests kept
- `test_search_embedding_consent.py`: KEEP 1: words without consent are never embedded and unreadable consent sends nothing; 3 of 6 tests kept
- `test_subtitles.py`: KEEP 2: downloaded subtitle files are valid, ordered and free of injected notes; 5 of 39 tests kept
- `test_transcribe_only.py`: KEEP 1: transcribe-only queues no automatic translation and stands down queued ones, audited; 3 of 20 tests kept
- `test_transcript_contract.py`: KEEP 3: statuses, routes, example bodies and English fields match the shared contract; 5 of 19 tests kept
- `test_transcript_db.py`: KEEP 2: the pipeline end to end on a real database; KEEP 1: the budget alerts and pauses once; KEEP 1: removed recordings and refused consent send and ship nothing; KEEP 2: English edits need edit rights and refuse a stale revision; 6 of 17 tests kept
- `test_transcript_export.py`: KEEP 1: exports show cost only to admins and no words of a withheld recording; 4 of 8 tests kept
- `test_transcript_export_db.py`: KEEP 2: refused recordings export no words; filters and the streamed CSV work; 2 of 3 tests kept
- `test_transcript_pipeline.py`: KEEP 5: throttled keys move on, missing models fall back, refusals are final; KEEP 1: nothing sent to a model reaches a log line; KEEP 2: a missing or summarised translation is failed, never guessed; KEEP 2: answers and drafts keep only real citations; KEEP 1: the budget and consent are read before every send; KEEP 2: a completed result becomes turns whichever shape it arrived in; 12 of 47 tests kept
- `test_transcript_read_only.py`: KEEP 1: other readers and post holders cannot change a transcript; 2 of 4 tests kept
- `test_transcript_scope_unified.py`: KEEP 1: transcript scope SQL binds scoped grants and keeps the privacy rule; 3 of 6 tests kept
- `test_transcription_parity.py`: KEEP 3: every shared transcription file matches and is listed in both portals; 3 of 4 tests kept
- `test_transcription_service.py`: KEEP 1: only normalised audio is uploaded; KEEP 5: throttling, refusals, budgets and adapter bugs move on or defer without crashing; KEEP 2: only a failed part is resent and parts stitch back in order; KEEP 1: the pause holds everything; 10 of 27 tests kept
- `test_transcription_service_portal.py`: KEEP 1: a missing settings row means paused and nothing is sent while paused; KEEP 2: no double payment for one recording; 6 of 14 tests kept
- `test_transcription_workdir.py`: KEEP 2: the sweep removes only our own stale files and a full disk refuses before any byte moves; 4 of 16 tests kept
- `test_usage_consent.py`: KEEP 1: usage consent is a real decision, never stored on observations, never future-dated; KEEP 1: withdrawal deletes what was stored and stops collection; refusals are respected; KEEP 1: the consent gate cannot lock out the master admin; 8 of 20 tests kept
- `test_workshop_audio.py`: KEEP 2: stage audio is queued once and never transcribed twice; KEEP 1: empty or oversized uploads are refused before any provider; KEEP 1: refused workshops store but never send; consented ones send; KEEP 1: withdrawal and refusals reach every send path and no workshop sends another's recording; 14 of 34 tests kept
- `test_workshop_transcripts.py`: KEEP 1: identity OCR keeps only checksum-valid numbers and masks them; KEEP 1: identity OCR is off without configuration; KEEP 2: the report annexure includes transcripts and never misreports a failed one; 7 of 40 tests kept

## Media, uploads, storage and signing

24 files and 312 tests before; 23 files and 130 tests after.

### Deleted files

- `test_media_list_q.py`: media list text filter (3 tests)

### Deleted tests

`test_artisan_card_photo_bounds.py`

- `test_a_normal_photo_is_still_scaled_for_the_card`: happy path

`test_identity_photo_retention.py`

- `test_the_vocabulary_has_exactly_two_words`: vocabulary parsing variants
- `test_the_word_store_is_honoured_whatever_case_and_padding_it_arrives_in`: vocabulary parsing variants
- `test_parse_retention_never_raises_on_anything`: vocabulary parsing variants
- `test_no_decision_reads_back_as_no_decision_whatever_the_column_holds`: vocabulary parsing variants
- `test_a_recorded_decision_reads_back_whole`: vocabulary parsing variants
- `test_discard_is_what_an_unrecognised_decision_does`: vocabulary parsing variants
- `test_the_stamp_records_who_decided_and_when_by_name`: stamp and metadata details
- `test_the_stamp_falls_back_to_the_email_when_an_account_has_no_name`: stamp and metadata details
- `test_writing_the_decision_keeps_every_other_piece_of_metadata`: stamp and metadata details
- `test_store_records_who_kept_it_and_when_and_keeps_the_file`: stamp and metadata details
- `test_storing_does_not_erase_metadata_the_upload_already_carried`: stamp and metadata details
- `test_an_admin_may_decide_about_anybody_s_photograph`: allowed path
- `test_a_photograph_already_gone_is_a_sentence_not_a_crash`: route detail variants
- `test_a_client_that_says_nothing_about_retention_gets_discard`: route detail variants
- `test_the_read_route_still_never_touches_the_database`: route detail variants
- `test_the_body_the_client_sends_is_the_body_the_route_takes`: route detail variants
- `test_over_http_store_keeps_it_and_names_the_keeper`: route detail variants
- `test_reading_a_photograph_marks_it_as_an_identity_card_before_any_decision`: marking variants
- `test_keeping_a_marked_photograph_replaces_the_mark_with_the_decision`: marking variants
- `test_a_colleague_s_photograph_in_a_workshop_you_can_edit_is_marked`: marking variants
- `test_only_a_photograph_that_exists_is_marked`: marking variants
- `test_reading_with_the_photograph_s_id_marks_it_before_the_card_is_read`: marking variants

`test_media_batch_read.py`

- `test_rows_go_through_the_single_reads_encoder_once_in_the_order_asked`: batching details
- `test_an_id_with_no_row_is_listed_as_missing_and_the_rest_still_answer`: batching details
- `test_nothing_asked_answers_nothing_without_a_query`: batching details
- `test_the_batch_route_is_matched_before_the_single_read`: route order

`test_media_cdn_permissions.py`

- `test_an_entitled_reader_gets_a_cdn_url`: allowed path

`test_media_cdn_signing.py`

- `test_the_lifetime_a_caller_asks_for_is_the_lifetime_signed`: signing parameters
- `test_inline_reads_stay_inline`: signing parameters
- `test_a_pem_with_escaped_newlines_signs_the_same_way`: signing parameters
- `test_with_the_switch_off_reads_stay_on_s3`: fallback to S3 when off or incomplete
- `test_an_incomplete_cdn_setting_falls_back_to_s3`: fallback to S3 when off or incomplete
- `test_a_signed_url_is_reused_for_the_same_window_as_before`: URL caching
- `test_a_download_redirects_to_the_cdn_with_the_same_cache_header`: redirect variants
- `test_a_preview_redirects_inline_to_the_cdn`: redirect variants

`test_media_derivation.py`

- `test_a_complete_provenance_is_kept_as_sent`: provenance passthrough details
- `test_the_engine_report_is_taken_as_the_engine_spells_it`: provenance passthrough details
- `test_an_ordinary_upload_names_no_original`: provenance passthrough details
- `test_a_missing_or_removed_original_is_not_found`: provenance passthrough details
- `test_only_a_photo_has_a_cleaned_copy`: provenance passthrough details
- `test_the_copy_remembers_whose_photo_it_was_even_through_a_second_cleaning`: lineage and list display
- `test_the_copy_takes_the_original_record_links_over_what_the_client_sent`: lineage and list display
- `test_lists_say_which_photos_have_cleaned_copies`: lineage and list display
- `test_a_cleaned_copy_downloads_as_a_cleaned_photo`: lineage and list display
- `test_deleting_media_answers_409_when_a_cleaned_copy_holds_the_original`: same rule as test 12 over HTTP

`test_media_entitlement.py`

- `test_the_withheld_photograph_is_reported_rather_than_dropped_in_silence`: allowed paths
- `test_the_designers_own_photograph_still_reaches_the_report`: allowed paths
- `test_an_admin_may_still_be_handed_every_file`: allowed paths
- `test_a_strangers_transcript_does_not_come_back_onto_the_stage`: allowed paths
- `test_the_designers_own_recording_is_still_listed_and_still_comes_back`: allowed paths
- `test_a_granted_co_designer_is_shown_the_workshops_own_recordings`: allowed paths
- `test_the_uploaders_own_transcript_still_travels`: allowed paths
- `test_an_admin_still_reads_every_transcript`: allowed paths
- `test_the_dataset_download_holder_keeps_their_own_uploads`: allowed paths
- `test_a_co_designer_keeps_the_bytes_of_a_file_tagged_to_their_own_workshop`: allowed paths
- `test_a_co_designer_is_handed_the_url_of_the_workshops_own_photograph`: allowed paths
- `test_the_media_route_now_agrees_with_the_transcripts_route_for_the_same_account`: allowed paths
- `test_the_uploaders_untagged_photograph_is_still_withheld_through_the_route`: allowed paths
- `test_a_designer_not_on_that_workshop_is_refused_the_same_photograph`: allowed paths
- `test_the_field_is_still_ACCEPTED_so_installed_clients_keep_uploading`: acceptance of ignored fields, covered by test 17
- `test_the_transcript_fields_are_still_ACCEPTED_so_installed_clients_keep_uploading`: acceptance of ignored fields, covered by test 17
- `test_public_encode_carries_the_workshops_only_when_the_call_site_passes_them`: encoder plumbing
- `test_the_workshop_scope_reaches_media_nested_inside_a_record`: encoder plumbing
- `test_professor_and_above_pays_for_no_workshop_query`: encoder plumbing
- `test_the_scope_is_composed_from_the_uploader_set_rather_than_replacing_it`: encoder plumbing

`test_media_naming.py`

- `test_an_old_capture_code_reads_as_the_convention`: convention details pinned by test_naming
- `test_a_section_recording_claims_no_question`: convention details pinned by test_naming
- `test_a_group_interview_is_named_for_its_head_count`: convention details pinned by test_naming
- `test_place_and_craft_come_from_loaded_relations`: convention details pinned by test_naming
- `test_an_upload_time_never_states_a_capture_time`: convention details pinned by test_naming
- `test_a_name_already_in_the_convention_is_kept`: convention details pinned by test_naming
- `test_a_transcript_is_the_clip_with_what_transcript`: convention details pinned by test_naming
- `test_first_of_a_colliding_group_is_not_numbered`: numbering variants
- `test_the_same_folder_names_the_same_way_whatever_order_the_rows_arrive_in`: numbering variants
- `test_rows_tied_to_the_microsecond_are_still_ordered`: numbering variants
- `test_naive_or_missing_createdat_does_not_crash_the_ordering`: numbering variants
- `test_a_transcript_is_numbered_against_its_own_folder`: numbering variants
- `test_a_group_of_any_size_is_fully_separated`: numbering variants
- `test_a_row_with_nothing_nameable_still_gets_a_numbered_name`: numbering variants
- `test_numbering_survives_a_gap_left_by_a_name_already_taken`: numbering variants
- `test_recorded_at_is_read_in_ist_to_the_minute`: formatting helpers
- `test_clip_stops_at_the_empty_string_and_not_at_the_budget`: formatting helpers
- `test_a_dot_in_a_name_is_not_mistaken_for_an_extension`: formatting helpers
- `test_a_real_extension_is_kept_and_lower_cased`: formatting helpers
- `test_folder_order_is_by_created_at_then_id`: formatting helpers
- `test_a_plain_dict_row_is_named_like_a_model_row`: formatting helpers

`test_media_orphan_recovery.py`

- `test_a_tag_only_orphan_is_listed`: listing and query-count variants
- `test_the_fk_orphans_are_still_listed_alongside_them`: listing and query-count variants
- `test_the_two_halves_come_back_newest_first_as_one_list`: listing and query-count variants
- `test_the_parent_lookup_is_one_query_per_type_not_one_per_row`: listing and query-count variants
- `test_an_untagged_row_is_never_an_orphan`: listing and query-count variants
- `test_relinking_a_step_leaves_the_files_workshop_alone`: listing and query-count variants

`test_media_presigned_reads.py`

- `test_with_the_flag_off_the_payload_is_what_it_was`: flag and TTL settings
- `test_with_the_flag_off_a_professor_sees_exactly_what_they_saw`: flag and TTL settings
- `test_a_zero_ttl_is_read_as_off`: flag and TTL settings
- `test_the_flag_defaults_to_on_in_the_declared_settings`: flag and TTL settings
- `test_the_ttl_defaults_to_fifteen_minutes`: flag and TTL settings
- `test_presigned_read_ttl_survives_an_environment_it_cannot_read`: flag and TTL settings
- `test_the_design_workshop_arm_still_admits_and_now_signs`: signing coverage variants
- `test_every_media_node_in_a_nested_payload_is_signed`: signing coverage variants
- `test_a_row_with_no_stored_url_is_left_alone`: signing coverage variants
- `test_a_signing_failure_falls_back_to_the_stored_url`: signing coverage variants
- `test_a_jpeg_is_still_inline_and_still_its_own_type`: allowed content types
- `test_a_pdf_is_inline_and_a_spreadsheet_is_not`: allowed content types
- `test_the_signer_and_the_upload_door_read_one_list`: allowed content types
- `test_a_signed_read_url_carries_a_sigv4_signature_and_an_expiry`: signer internals
- `test_the_default_disposition_is_still_attachment`: signer internals
- `test_an_inline_disposition_is_what_the_encoder_asks_for`: signer internals
- `test_an_unknown_disposition_is_spelled_attachment`: signer internals

`test_media_processing_jobs.py`

- `test_every_panel_filter_pill_is_accepted`: filter pills and fields
- `test_the_all_pill_still_issues_the_failed_count_probe`: filter pills and fields
- `test_the_failure_reason_travels_with_a_failed_job`: filter pills and fields
- `test_a_record_status_is_refused_and_the_422_names_the_job_statuses`: status validation variants
- `test_a_lowercase_or_unknown_status_is_a_422_not_a_500`: status validation variants

`test_media_queue_lock_and_bounds.py`

- `test_the_heartbeat_stops_when_the_job_finishes`: heartbeat and requeue variants
- `test_a_stale_job_with_attempts_left_is_requeued`: heartbeat and requeue variants

`test_media_queue_terminal_state.py`

- `test_the_clip_is_left_alone_while_attempts_remain`: variants of the kept tests
- `test_a_failure_to_write_the_clip_does_not_mask_the_jobs_own_failure`: variants of the kept tests
- `test_a_refinement_that_succeeds_is_still_used`: variants of the kept tests
- `test_stale_recovery_runs_only_for_callers_that_asked_for_it`: backoff scheduling details
- `test_a_throttled_batch_parks_every_queued_transcription_job`: backoff scheduling details
- `test_measurement_jobs_are_not_parked_by_a_transcription_backoff`: backoff scheduling details
- `test_the_deferred_job_waits_as_long_as_the_pause_and_not_thirty_seconds`: backoff scheduling details
- `test_a_provider_retry_after_is_honoured_by_both_writes`: backoff scheduling details
- `test_the_park_never_pulls_a_longer_hold_forward`: backoff scheduling details

`test_media_recovery_finalize.py`

- `test_a_job_with_attempts_remaining_is_requeued`: requeue variants
- `test_the_row_one_short_of_the_ladder_is_still_requeued`: requeue variants
- `test_a_mixed_batch_is_sorted_row_by_row`: requeue variants
- `test_a_row_with_no_max_attempts_is_given_a_run`: requeue variants
- `test_the_error_names_the_worker_that_did_not_survive`: error wording
- `test_an_exhausted_job_with_no_worker_recorded_still_says_something`: error wording
- `test_a_hand_inserted_row_with_zero_max_attempts_is_not_immortal`: covered by test_media_queue_lock_and_bounds
- `test_handle_job_failure_still_writes_the_clip_through_the_shared_writer`: shared writer wiring

`test_media_retry_guard.py`

- `test_a_terminal_job_is_requeued`: allowed path
- `test_the_requeued_job_is_runnable_immediately`: allowed path
- `test_an_unknown_job_is_still_a_404_and_not_a_409`: 404 detail

`test_media_storage_private.py`

- `test_terraform_media_prefix_is_not_publicly_readable`: source-text checks of Terraform
- `test_terraform_aborts_abandoned_media_multipart_uploads`: source-text checks of Terraform

`test_presign_validation.py`

- `test_the_refusal_is_one_terse_sentence`: wording
- `test_application_octet_stream_is_accepted`: allowed variants
- `test_the_phones_own_apk_is_accepted`: allowed variants
- `test_a_charset_parameter_does_not_change_the_answer`: allowed variants
- `test_the_largest_object_this_deployment_actually_holds_still_fits`: ceiling edge cases
- `test_a_size_exactly_at_the_ceiling_is_accepted`: ceiling edge cases
- `test_an_unconfigured_ceiling_disables_the_size_check_only`: ceiling edge cases
- `test_no_declared_size_is_not_read_as_zero`: ceiling edge cases
- `test_both_upload_routes_run_the_same_gate`: wiring check
- `test_complete_does_not_refuse_what_the_fleet_actually_completes_with`: allowed completion paths
- `test_the_size_claim_is_not_re_checked_at_complete`: allowed completion paths

`test_reader_media_and_pool_directory.py`

- `test_an_inspector_reads_the_files_of_the_workshop_they_inspect`: allowed paths
- `test_a_post_holder_reads_the_files_of_the_workshop_they_are_posted_to`: allowed paths
- `test_both_reads_carry_the_workshops_own_questions`: list and filter details
- `test_the_unfiltered_list_is_the_inspectors_rows`: list and filter details
- `test_each_filter_narrows_the_inspectors_own_rows`: list and filter details
- `test_a_status_outside_the_vocabulary_is_a_422_not_an_empty_list`: list and filter details
- `test_the_pool_reviewers_see_only_workshops_that_opened_a_piece`: pool listing variants
- `test_a_listed_workshops_pool_round_opens_for_a_stranger`: pool listing variants

`test_upload_bounds.py`

- `test_a_file_inside_the_limit_comes_back_whole`: reader edge cases
- `test_a_file_exactly_at_the_limit_is_accepted`: reader edge cases
- `test_an_empty_upload_returns_empty_rather_than_raising`: reader edge cases
- `test_the_multipart_envelope_does_not_cost_a_caller_their_upload`: reader edge cases
- `test_an_unusable_content_length_falls_through_to_the_loop`: reader edge cases
- `test_a_request_object_with_no_headers_at_all_is_simply_no_evidence`: reader edge cases
- `test_no_request_is_a_supported_call_and_still_bounded`: reader edge cases
- `test_the_read_is_chunked_rather_than_one_read_to_eof`: reader edge cases
- `test_the_refusal_is_one_sentence_naming_the_limit_in_mb`: refusal wording
- `test_the_purpose_names_the_thing_the_route_asked_for`: refusal wording
- `test_both_refusals_read_identically`: refusal wording
- `test_a_remedy_is_appended_as_a_second_sentence_and_does_not_replace_the_first`: refusal wording
- `test_a_site_that_passes_no_remedy_is_unchanged`: refusal wording
- `test_the_remedy_reaches_the_header_refusal_too`: refusal wording
- `test_a_remedy_stays_one_short_line`: refusal wording
- `test_the_workbook_door_passes_its_callers_sentence_through_verbatim`: workbook door wording and allowed extensions
- `test_the_workbook_door_accepts_every_extension_openpyxl_can_open`: workbook door wording and allowed extensions
- `test_a_part_with_no_filename_reaches_the_parser`: workbook door wording and allowed extensions
- `test_the_questionnaire_doors_two_sentences_did_not_change`: workbook door wording and allowed extensions

`test_upload_landing.py`

- `test_an_upload_that_is_already_in_storage_completes_on_the_first_look`: happy paths
- `test_an_upload_that_lands_a_moment_late_is_waited_for`: happy paths

### Parametrize lists cut down

- `test_identity_photo_retention.py::test_anything_that_is_not_the_word_store_resolves_to_discard`: 18 to 3 cases
- `test_media_derivation.py::test_a_provenance_that_does_not_say_how_the_copy_was_made_is_refused`: 13 to 3 cases
- `test_media_file_missing.py::test_a_head_that_storage_refuses_or_cannot_find_reads_as_a_missing_file`: 5 to 3 cases
- `test_presign_validation.py::test_a_type_the_fleet_sends_is_accepted`: 23 to 3 cases

### Kept

- `test_artisan_card_photo_bounds.py`: KEEP 1: an oversized pixel count is refused before decoding; 1 of 2 tests kept
- `test_identity_photo_retention.py`: KEEP 1: an identity card photo is discarded unless the owner explicitly stores it; KEEP 2: discard leaves nothing, shared bytes survive, a storage failure keeps the row; KEEP 1: only the uploader's designers decide, and only about photographs; KEEP 1: marks never overwrite decisions and never reach photos outside your workshops; 12 of 34 tests kept
- `test_media_batch_read.py`: KEEP 1: the batch read is bounded; 1 of 5 tests kept
- `test_media_cdn_permissions.py`: KEEP 1: a withheld file never gets a CDN URL; 1 of 2 tests kept
- `test_media_cdn_signing.py`: KEEP 1: CDN URLs are signed for the object with a verifiable policy; KEEP 1: backups are never CDN-signed and no URL crosses the switch; 4 of 12 tests kept
- `test_media_derivation.py`: KEEP 2: a derived copy must say how it was made and name its original; KEEP 1: the original's access rule governs its cleaned copy; KEEP 2: an original with a copy cannot be deleted; completion resolves the original first; 6 of 16 tests kept
- `test_media_entitlement.py`: KEEP 1: reports and offline sources never carry files the caller may not download; KEEP 1: strangers' transcripts and recordings are withheld on every route; KEEP 1: client-supplied URLs and transcripts are ignored; KEEP 3: a whole shipped client body still succeeds; KEEP 1: the dataset download flag does not hand over every file; KEEP 1: workshop tags confer access only to members of a live workshop and fail closed; 19 of 39 tests kept
- `test_media_file_missing.py`: KEEP 2: a refused or missing object reads as a missing file; 1 of 1 tests kept
- `test_media_naming.py`: KEEP 2: download names are S3-safe and never collide or lose their number; 3 of 24 tests kept
- `test_media_orphan_recovery.py`: KEEP 2: a file with a live parent is never an orphan, and orphans can be relinked; 2 of 8 tests kept
- `test_media_presigned_reads.py`: KEEP 1: entitled files are signed and withheld ones never are; KEEP 1: HTML, SVG and untyped files are signed as inert attachments; KEEP 2: signing never changes the stored row; 6 of 23 tests kept
- `test_media_processing_jobs.py`: KEEP 1: the job filter never widens the caller's scope; 1 of 6 tests kept
- `test_media_queue_lock_and_bounds.py`: KEEP 2: running jobs keep their lock and exhausted jobs end; KEEP 1: a queued measurement never reads an oversized object into memory; 4 of 6 tests kept
- `test_media_queue_terminal_state.py`: KEEP 2: exhausted jobs mark the clip failed without touching an existing transcript; KEEP 1: transcribe-only never pays for a refinement; KEEP 2: throttling costs a job no attempt; 6 of 15 tests kept
- `test_media_record_access_gates.py`: KEEP 1: subset grants, reviewers, workshop tags and deleted sessions gate media writes and exports; 5 of 5 tests kept
- `test_media_record_access_reads.py`: KEEP 1: grant scope, removed media and view-only members on the read side; 6 of 6 tests kept
- `test_media_recovery_finalize.py`: KEEP 2: stale exhausted jobs are finalised, their clips written safely, the sweep never abandoned; 5 of 13 tests kept
- `test_media_retry_guard.py`: KEEP 1: retries are admin only, never re-send a finished job and write nothing when refused; 5 of 8 tests kept
- `test_media_storage_private.py`: KEEP 1: media stays private: signed reads, bounded presigns, no permanent URLs anywhere; KEEP 1: script-capable types are never uploaded or served inline and v2 presigns are bounded; 15 of 17 tests kept
- `test_presign_validation.py`: KEEP 1: browser-executable and unknown types are refused at presign; KEEP 2: the types the fleet sends are accepted; KEEP 1: declared sizes over the ceiling are refused; KEEP 1: completion refuses a swapped type with the same deny list; 8 of 19 tests kept
- `test_reader_media_and_pool_directory.py`: KEEP 1: only the workshop's own inspector or post holder reads its files; KEEP 1: the file reads are not write doors and never widen other reads or filters; KEEP 1: the pool directory is refused to whoever the pool round refuses; 10 of 18 tests kept
- `test_upload_bounds.py`: KEEP 1: upload bodies are bounded by header and by stream; KEEP 1: the workbook door refuses wrong files and still bounds the body; 6 of 25 tests kept
- `test_upload_landing.py`: KEEP 6: completion checks storage first and never records an upload that did not land; 3 of 5 tests kept

## Questionnaire

28 files and 331 tests before; 26 files and 138 tests after.

### Deleted files

- `test_questionnaire_form_contract.py`: every remaining check reads client or route source as text, or checks a descriptive JSON for self-consistency
- `test_questionnaire_interview_filters.py`: list filter plumbing (4 tests)

### Deleted tests

`test_questionnaire_artisan_set_scope.py`

- `test_the_scope_is_part_of_the_key_so_two_workshops_are_two_sittings`: key helper details
- `test_the_two_workshop_tables_get_their_own_slot`: key helper details
- `test_none_and_empty_string_mean_the_same_unfiled_scope`: key helper details
- `test_an_artisan_less_interview_still_has_no_key_at_all`: key helper details
- `test_the_scope_arguments_have_no_defaults`: key helper details
- `test_the_fold_still_folds_inside_one_scope`: fold and lookup variants
- `test_by_artisans_answers_per_scope`: fold and lookup variants
- `test_re_filing_an_interview_rewrites_its_key_with_no_artisan_change`: fold and lookup variants
- `test_the_web_client_spells_the_key_the_way_python_does`: source-text checks of the clients
- `test_the_handset_groups_interviews_by_workshop_too`: source-text checks of the clients
- `test_the_reconcile_script_recomputes_with_each_rows_own_scope`: reconcile script plumbing

`test_questionnaire_audit_units.py`

- `test_an_identical_resend_of_somebody_elses_answer_is_unchanged_not_rejected`: same rule as test 1
- `test_the_answers_put_refuses_an_empty_batch_and_narrows_what_it_returns`: batch and removal-flag details
- `test_a_notes_only_answer_counts_as_answered`: batch and removal-flag details
- `test_without_may_remove_absent_questions_are_kept_and_reported`: batch and removal-flag details
- `test_with_may_remove_blank_answer_rows_go_before_the_question`: batch and removal-flag details

`test_questionnaire_chips.py`

- `test_the_chips_name_the_section_the_form_the_people_the_day_and_the_workshop`: chip display
- `test_who_answered_comes_before_who_was_present_and_a_question_names_its_section`: chip display
- `test_the_capture_day_is_shown_only_when_it_is_not_the_session_day_and_is_read_in_india_time`: chip display
- `test_a_take_with_no_session_and_no_targets_still_has_chips`: chip display
- `test_repeated_and_comma_separated_values_are_one_list`: filter parsing variants
- `test_a_bad_value_is_a_validation_failure`: filter parsing variants
- `test_what_narrows_a_form_and_what_narrows_its_sessions`: narrowing description

`test_questionnaire_clip_consent.py`

- `test_an_interview_that_names_no_workshop_is_exactly_as_ungated_as_before`: allowed paths
- `test_an_interview_this_server_cannot_find_is_an_orphan_and_not_a_refusal`: allowed paths
- `test_a_row_that_is_not_questionnaire_material_never_pays_for_the_lookup`: allowed paths
- `test_an_interview_whose_workshop_never_answered_is_sent`: allowed paths
- `test_a_granted_workshop_permits_the_send_and_names_the_workshop`: allowed paths
- `test_a_workshop_that_no_longer_exists_holds_no_refusal_and_is_sent`: allowed paths
- `test_the_typed_foreign_key_is_read_before_the_free_text_tag`: tag lookup details
- `test_the_tag_is_the_fallback_for_a_row_that_carries_no_foreign_key`: tag lookup details
- `test_the_tag_is_matched_loosely_because_nothing_normalises_it`: tag lookup details

`test_questionnaire_consolidation.py`

- `test_sections_and_questions_read_in_questionnaire_order_not_by_interview`: ordering, attribution and dating details
- `test_conflicting_answers_are_ordered_most_recent_first`: ordering, attribution and dating details
- `test_one_answer_repeated_verbatim_is_not_a_conflict`: ordering, attribution and dating details
- `test_solo_sitting_answer_is_attributed_to_the_artisan`: ordering, attribution and dating details
- `test_attribution_is_a_function_of_the_sitting_size_only`: ordering, attribution and dating details
- `test_every_answer_row_names_its_source_and_date`: ordering, attribution and dating details
- `test_date_basis_is_reported_when_interview_date_is_absent`: ordering, attribution and dating details
- `test_interview_date_wins_when_present`: ordering, attribution and dating details
- `test_clip_naming_a_question_lands_on_that_question`: ordering, attribution and dating details
- `test_clip_naming_only_a_section_lands_on_the_section_not_a_question`: ordering, attribution and dating details
- `test_csv_has_one_row_per_answer_so_a_conflict_stays_legible`: ordering, attribution and dating details
- `test_csv_spells_out_unattributable_answers`: ordering, attribution and dating details
- `test_csv_carries_recordings_and_their_transcripts`: ordering, attribution and dating details
- `test_unknown_artisan_yields_none`: ordering, attribution and dating details
- `test_the_answer_key_reads_a_formatted_answer_as_its_prose`: rich-text and empty-answer details
- `test_the_answer_key_still_folds_whitespace_and_case`: rich-text and empty-answer details
- `test_the_same_answer_typed_once_formatted_is_not_a_conflict`: rich-text and empty-answer details
- `test_the_payload_carries_prose_and_never_the_documents_json`: rich-text and empty-answer details
- `test_the_csv_cell_carries_prose_too`: rich-text and empty-answer details
- `test_an_empty_document_is_not_consolidated_as_an_answer`: rich-text and empty-answer details
- `test_an_empty_document_with_a_note_is_still_kept`: rich-text and empty-answer details

`test_questionnaire_core.py`

- `test_the_role_may_be_an_enum`: role plumbing
- `test_ministry_admin_authoring_is_withheld_on_designer_portal_android_only`: role plumbing
- `test_the_content_admins_are_the_portals_own`: role plumbing
- `test_what_is_never_locked`: binding and override details
- `test_the_resolution_order`: binding and override details
- `test_several_bindings_and_no_primary_show_the_picker_grouped_by_kind`: binding and override details
- `test_a_form_that_may_not_be_offered_is_skipped`: binding and override details
- `test_the_section_override_keeps_three_states`: binding and override details
- `test_a_guest_needs_a_name_and_self_is_the_caller`: guest, rich text and alias details
- `test_rich_text_flattens_with_designer_portal_rules`: guest, rich text and alias details
- `test_an_answer_keeps_its_text_and_flattens_a_document_sent_alone`: guest, rich text and alias details
- `test_the_override_is_the_shared_status_and_the_old_alias_is_read_as_completed`: guest, rich text and alias details
- `test_a_phone_reports_what_its_outbox_holds_in_four_headers_and_is_written_once_a_minute`: header and digest parsing
- `test_a_sha_lookup_takes_up_to_fifty_hex_digests_and_lowers_them`: header and digest parsing

`test_questionnaire_dr_v2_db.py`

- `test_a_session_keeps_the_start_sheet_fix_and_an_admin_sets_the_global_default`: start sheet default variant
- `test_a_researcher_may_use_a_bound_shared_default_or_own_form_on_a_workshop`: allowed path

`test_questionnaire_dr_wiring.py`

- `test_every_port_is_served_on_designer_portal`: route mount lists
- `test_the_shared_routes_are_mounted`: route mount lists
- `test_recording_never_asks_the_gate`: wiring details
- `test_a_typed_answer_or_a_take_counts_towards_a_section_task`: wiring details
- `test_the_build_headers_are_read_by_number_not_name`: wiring details
- `test_the_app_version_middleware_is_installed`: wiring details
- `test_coverage_for_a_design_workshop_sends_every_artisan_and_an_empty_one_gets_a_grid`: wiring details

`test_questionnaire_feature_parity.py`

- `test_only_designer_portal_android_may_be_not_applicable`: matrix rule detail
- `test_every_required_client_has_its_marker`: source-text markers in the clients

`test_questionnaire_filters_db.py`

- `test_the_sessions_list_filters_by_state_and_counts_every_state`: state counts display
- `test_the_latest_outbox_report_per_install_is_kept_and_listed_oldest_first`: outbox report listing
- `test_the_forms_library_and_the_filter_options`: options listing
- `test_a_page_costs_the_same_reads_for_three_takes_or_eleven`: read counts, performance

`test_questionnaire_forms.py`

- `test_the_pro_forma_is_a_workbook_excel_will_open_without_offering_to_repair_it`: template and parser details
- `test_the_pro_forma_carries_no_example_questions_to_import_by_accident`: template and parser details
- `test_the_round_trip_survives_being_run_twice`: template and parser details
- `test_several_sittings_round_trip_as_several_sittings`: template and parser details
- `test_columns_may_be_renamed_reordered_and_pushed_down_the_sheet`: template and parser details
- `test_a_section_named_once_carries_down_the_rows_beneath_it`: template and parser details
- `test_an_unreadable_required_value_is_reported_with_its_excel_row_number`: template and parser details
- `test_a_formula_with_no_cached_result_is_reported_as_a_formula_not_as_a_blank_row`: template and parser details
- `test_a_section_code_is_derived_from_the_title_so_inserting_a_section_does_not_renumber`: template and parser details
- `test_uploading_a_filled_in_pro_forma_creates_a_questionnaire_with_its_answers`: template and parser details
- `test_an_unanswered_question_is_reworded_in_place_with_no_ceremony`: unanswered-question edit variants
- `test_a_question_someone_only_tabbed_past_can_still_be_deleted`: unanswered-question edit variants
- `test_a_questionnaire_attaches_to_a_workshop_and_shows_up_in_the_dropdown`: attach variants
- `test_a_questionnaire_cannot_be_attached_to_a_deleted_workshop`: attach variants
- `test_the_report_annexure_prints_a_two_section_form_section_by_section`: report formatting
- `test_a_recorded_answer_is_inside_the_generated_docx_file`: report formatting
- `test_a_questionnaire_title_a_designer_typed_cannot_split_its_own_warning`: report formatting
- `test_the_interviewer_and_the_form_owner_may_both_correct_a_sitting`: allowed path

`test_questionnaire_interchange.py`

- `test_a_question_set_round_trips_as_a_brand_new_questionnaire_rather_than_an_edit`: interchange format details
- `test_the_provenance_rows_on_the_details_sheet_do_not_overwrite_the_description`: interchange format details
- `test_the_two_downloads_have_different_file_names`: interchange format details
- `test_the_pro_forma_still_parses_after_the_details_sheet_learned_extra_rows`: interchange format details
- `test_a_retired_question_is_not_sent_on_in_a_question_set`: interchange format details
- `test_importing_a_question_set_creates_an_empty_questionnaire`: interchange format details
- `test_answers_typed_into_a_blank_pro_forma_are_still_imported_and_still_the_uploaders`: interchange format details
- `test_the_supersede_columns_are_in_the_schema_and_not_only_in_the_migration`: schema meta check
- `test_an_unanswered_default_question_is_reworded_in_place_with_no_ceremony`: edit variants
- `test_help_text_and_position_stay_editable_on_an_answered_default_question`: edit variants
- `test_removing_an_answered_default_question_stamps_that_it_carried_evidence`: edit variants

`test_questionnaire_interview_merge.py`

- `test_patch_409_names_the_interview_that_holds_the_set`: refusal wording

`test_questionnaire_kinds.py`

- `test_the_two_kinds_the_owner_asked_for_are_both_here`: vocabulary meta checks
- `test_there_is_no_other_kind_token`: vocabulary meta checks
- `test_every_kind_maps_to_a_stage_and_every_stage_is_real`: vocabulary meta checks
- `test_the_two_kinds_land_on_the_two_stages_that_were_argued_for`: vocabulary meta checks
- `test_an_unstated_kind_is_silence_and_not_a_kind`: vocabulary meta checks
- `test_an_unknown_token_prints_itself_rather_than_not_stated`: vocabulary meta checks
- `test_the_web_mirror_carries_the_same_tokens_and_the_same_labels`: source-text mirrors of the clients
- `test_the_android_mirror_carries_the_same_tokens_and_the_same_labels`: source-text mirrors of the clients
- `test_both_clients_word_the_unstated_state_identically`: source-text mirrors of the clients
- `test_the_order_the_pickers_draw_is_the_same_on_both_clients`: source-text mirrors of the clients
- `test_the_annexure_groups_by_stage_in_stage_order`: annexure grouping
- `test_unstated_questionnaires_keep_the_old_flat_shape`: annexure grouping
- `test_stated_kinds_sort_before_the_unstated_remainder`: annexure grouping
- `test_an_unknown_kind_groups_under_itself_rather_than_vanishing`: annexure grouping
- `test_the_annexure_index_names_the_kind_of_every_row`: annexure grouping
- `test_the_kind_can_be_set_and_cleared_back_to_not_stated`: set and clear variants
- `test_a_reused_questionnaire_keeps_the_kind_and_not_the_workshop`: set and clear variants
- `test_the_refusal_names_the_roles_and_who_to_ask`: wording

`test_questionnaire_live_fixes.py`

- `test_a_content_admins_re_upload_removes_the_questions_it_leaves_out`: admin variant of test 1
- `test_the_author_or_an_admin_takes_a_section_out_and_nobody_else`: covered by test_questionnaire_audit_units
- `test_the_author_or_an_admin_removes_a_question_and_nobody_else`: covered by test_questionnaire_audit_units
- `test_the_author_or_an_admin_edits_the_form_and_nobody_else`: covered by test_questionnaire_audit_units
- `test_an_admins_re_upload_deletes_a_question_whose_only_answer_rows_are_blank`: blank-answer variant
- `test_a_retired_question_is_rejected_alone_and_the_rest_of_the_batch_is_saved`: covered by test_questionnaire_audit_units
- `test_somebody_elses_answer_is_rejected_alone_and_an_identical_resend_is_fine`: covered by test_questionnaire_audit_units

`test_questionnaire_parity.py`

- `test_the_package_imports_no_portal_code`: import hygiene
- `test_a_port_patch_reaches_the_portal_module`: wiring detail

`test_questionnaire_reuse.py`

- `test_the_copy_carries_every_section_and_question_in_its_own_section`: copy contents details
- `test_retired_questions_do_not_come_across`: copy contents details
- `test_removing_the_target_gate_lets_the_injection_straight_back`: mutation self-check
- `test_a_designer_who_does_not_own_the_source_may_still_reuse_it`: allowed paths
- `test_an_unattached_copy_needs_no_workshop_at_all`: allowed paths
- `test_reuse_at_the_same_workshop_is_allowed`: allowed paths
- `test_a_second_copy_at_one_workshop_is_numbered_up_past_a_deactivated_one`: numbering
- `test_an_unattached_copy_is_numbered_against_the_callers_own_templates`: numbering
- `test_an_empty_string_workshop_id_is_refused_by_the_schema`: input and wording details
- `test_a_source_with_nothing_left_to_copy_still_reads_as_a_sentence`: input and wording details
- `test_a_deactivated_source_is_reusable_and_the_copy_is_in_use`: input and wording details
- `test_the_description_travels_unless_it_is_explicitly_cleared`: input and wording details

`test_questionnaire_schema_parity.py`

- `test_the_shared_reference_has_blocks`: meta check
- `test_the_migration_of_the_unification_exists_in_this_portal`: migration presence check

`test_questionnaire_start_sheet_contract.py`

- `test_the_portal_form_contract_does_not_declare_the_start_sheet_again`: contract duplication meta check

`test_questionnaire_unify.py`

- `test_the_deferred_migrations_split_into_statements`: statement splitting helper
- `test_the_plan_reproduces_the_production_figures`: production figures snapshot

`test_questionnaire_write_path_access.py`

- `test_removing_the_write_gate_brings_the_injection_straight_back`: mutation self-check
- `test_the_owner_still_records_sittings_and_answers_on_their_own_attached_form`: allowed paths
- `test_any_designer_still_answers_an_unattached_form_handed_to_them`: allowed paths

`test_seed_shared_questionnaire.py`

- `test_the_published_row_exists_and_is_shared`: seed contents
- `test_it_is_filed_as_a_workshop_interview`: seed contents
- `test_it_carries_the_whole_instrument`: seed contents
- `test_a_designer_sees_it_without_owning_it`: seed contents

`test_seed_toolkit_questionnaires.py`

- `test_the_instrument_is_published_and_unattached`: seed contents
- `test_the_instrument_carries_its_whole_corpus`: seed contents
- `test_the_two_rows_are_tellable_apart_at_a_glance`: seed contents
- `test_a_designer_who_owns_nothing_sees_both`: seed contents
- `test_a_designer_can_use_it_as_is`: seed contents
- `test_a_designer_can_reuse_it_to_edit`: seed contents
- `test_the_vendored_corpus_is_the_shape_the_seeder_promises`: seed contents

### Kept

- `test_questionnaire_artisan_set_scope.py`: KEEP 2: the migration and the recompute write the same set key and are safe to rerun; KEEP 2: two workshops keep two sittings and a re-file onto a taken scope does not land; 5 of 16 tests kept
- `test_questionnaire_audit_units.py`: KEEP 1: other people's answers are never changed, and resends are not falsely refused; KEEP 2: folds, re-uploads and new sections are single transactions; KEEP 2: deleted interviews are soft deleted and every reader filters them; KEEP 1: only the author or an admin removes sections, questions and forms; 11 of 16 tests kept
- `test_questionnaire_chips.py`: KEEP 3: the shared chip vectors and filter keys are the server's; KEEP 1: filter values are bound and escaped, never inlined; 5 of 12 tests kept
- `test_questionnaire_clip_consent.py`: KEEP 1: a refused or unreadable workshop consent stops the clip; 4 of 13 tests kept
- `test_questionnaire_consolidation.py`: KEEP 2: every answer is present, conflicts are kept, unfiled clips are listed; KEEP 2: group answers are never attributed to one artisan; KEEP 2: every CSV row matches the header; KEEP 1: the payload carries no identity numbers; 6 of 27 tests kept
- `test_questionnaire_core.py`: KEEP 1: only the author or a content admin changes a form; KEEP 1: answered text is locked to others and every answer has exactly one owner; KEEP 3: kinds and vocabularies match the shared JSON; KEEP 2: section takes are counted once and record-by is never null; 9 of 23 tests kept
- `test_questionnaire_dr_v2_db.py`: KEEP 2: guest sessions, old clients and session places land correctly in the database; 3 of 5 tests kept
- `test_questionnaire_dr_wiring.py`: KEEP 1: questionnaire v2 is dark and inert while switched off; KEEP 1: the gate reads the subjects and the design workshop; 4 of 11 tests kept
- `test_questionnaire_feature_parity.py`: KEEP 3: the feature registry is complete and served by this portal; 2 of 4 tests kept
- `test_questionnaire_filters_db.py`: KEEP 5: session and recording lists filter and page to the last row; KEEP 2: digest lookups and whole-session takes count correctly; 5 of 9 tests kept
- `test_questionnaire_forms.py`: KEEP 2: workbook import round-trips, never drops a question, refuses foreign or empty files; KEEP 2: answered questions are superseded or retired, never rewritten or orphaned; KEEP 1: who may attach, reword, re-own and download a form's sittings; KEEP 2: an unanswered questionnaire is never silently absent from the report; 19 of 37 tests kept
- `test_questionnaire_interchange.py`: KEEP 1: question sets carry no answers or names; KEEP 1: only the full workbook is restricted and nobody else's answers become yours; KEEP 2: answered default questions are superseded once, never overwritten; 7 of 18 tests kept
- `test_questionnaire_interview_merge.py`: KEEP 2: merges move everything, refuse conflicts, cross-workshop and self merges, behind the edit gate; KEEP 1: the detail read still withholds media URLs from others; 6 of 7 tests kept
- `test_questionnaire_kinds.py`: KEEP 3: a bad kind is refused at every door; KEEP 2: creates are one transaction, write the whole tree and never collide; 6 of 24 tests kept
- `test_questionnaire_live_fixes.py`: KEEP 6: re-uploads remove left-out questions, and only for the author or an admin; KEEP 6: notes-only answers retire, typed answers are reported, strangers get only their rows; 5 of 12 tests kept
- `test_questionnaire_parity.py`: KEEP 3: every shared questionnaire file matches and is listed in both portals; KEEP 3: each portal serves the ports; 4 of 6 tests kept
- `test_questionnaire_reuse.py`: KEEP 1: a copy carries no sittings, answers or respondents; KEEP 1: reuse into a workshop you cannot write is refused; KEEP 2: the copy and the original are independent; KEEP 2: bad targets and failures write nothing; 9 of 21 tests kept
- `test_questionnaire_schema_parity.py`: KEEP 3: the shared schema blocks, tables and enums are in this portal; 3 of 5 tests kept
- `test_questionnaire_soft_delete.py`: KEEP 2: forms and sittings are soft deleted, restorable, and only by the right people; 3 of 3 tests kept
- `test_questionnaire_start_sheet_contract.py`: KEEP 3: the start sheet matches the shared contract and is stored where the portal files a session; 3 of 4 tests kept
- `test_questionnaire_unified_authoring.py`: KEEP 2: authoring writes the unified tables; 2 of 2 tests kept
- `test_questionnaire_unify.py`: KEEP 2: the unify migration keeps lineage, detects conflicts, stops on blockers and undoes exactly; 4 of 6 tests kept
- `test_questionnaire_unify_migration_db.py`: KEEP 2: the unify migration's tables, bindings and lineage in the database; 3 of 3 tests kept
- `test_questionnaire_write_path_access.py`: KEEP 1: strangers cannot start sittings or answer on another workshop's form; 4 of 7 tests kept
- `test_seed_shared_questionnaire.py`: KEEP 2: rerunning the seed changes nothing and never rewords an answered question; 2 of 6 tests kept
- `test_seed_toolkit_questionnaires.py`: KEEP 2: the seed leaves other instruments alone, is idempotent, never rewords answers, refuses a bad corpus; 4 of 11 tests kept

## Questionnaire v2, instruments, workbooks and interviews

1 files and 2 tests before; 1 files and 2 tests after.

### Kept

- `test_interview_live_fixes.py`: KEEP 6: a shared interview cannot be overwritten and a soft delete restores whole; 2 of 2 tests kept

## Reports (A to O)

24 files and 420 tests before; 20 files and 59 tests after.

### Deleted files

- `test_report_attachments.py`: report wording for attached files (12 tests)
- `test_report_custom_section_tier_warning.py`: warning wording (12 tests)
- `test_report_empty_note.py`: empty-field note display (8 tests)
- `test_report_map_districts.py`: district placement on the report map (6 tests)

### Deleted tests

`test_report_ai_layers.py`

- `test_an_accepted_layer_with_no_text_prints_nothing_but_is_reported`: warning wording
- `test_the_designer_is_told_what_acceptance_left_out`: warning wording
- `test_a_fully_accepted_set_raises_no_warning`: warning wording
- `test_the_designer_is_warned_when_invented_prose_is_going_into_the_file`: warning wording
- `test_an_expansion_carries_a_caution_above_the_prose_and_no_other_kind_does`: caution wording
- `test_a_transcript_from_a_recording_says_its_speaker_labels_were_guessed`: caution wording
- `test_a_layer_with_no_speaker_turns_carries_no_caution_about_them`: caution wording
- `test_turns_a_designer_typed_are_never_described_as_a_machines_guess`: caution wording
- `test_a_withheld_passage_is_not_cautioned_about_labels_it_does_not_print`: caution wording
- `test_a_translation_prints_both_languages_and_never_only_the_one_it_is_in`: translation display
- `test_a_translation_whose_source_language_nobody_recorded_says_so_in_words`: translation display
- `test_a_translation_from_code_switched_speech_is_explained_rather_than_printed_as_a_token`: translation display
- `test_a_supplied_note_is_quoted_as_the_source_and_elided_rather_than_printed_whole`: translation display
- `test_every_kind_is_titled_as_machine_work`: headings and provenance wording
- `test_the_heading_of_a_printed_layer_says_it_is_machine_made`: headings and provenance wording
- `test_the_tier_is_printed_in_words_and_never_as_a_bare_number`: headings and provenance wording
- `test_the_index_table_names_the_tier_and_the_acceptor_for_every_row`: headings and provenance wording
- `test_an_unrecorded_model_is_said_in_words_not_left_blank`: headings and provenance wording
- `test_a_recorded_model_and_version_both_reach_the_page`: headings and provenance wording
- `test_multi_is_explained_rather_than_printed_as_a_token`: headings and provenance wording
- `test_the_provenance_names_who_accepted_it_and_when`: headings and provenance wording
- `test_an_unresolved_acceptor_is_printed_as_an_account_and_never_as_a_bare_id`: headings and provenance wording
- `test_no_wording_in_the_annexure_claims_the_whole_document_is_listed_here`: headings and provenance wording
- `test_the_source_is_named_so_a_reader_can_trace_it_back`: headings and provenance wording
- `test_no_template_carries_the_section_by_default`: template splicing details
- `test_the_template_is_returned_unchanged_when_nobody_asks`: template splicing details
- `test_asking_for_it_splices_exactly_one_section`: template splicing details
- `test_the_annexure_never_interrupts_the_narrative`: template splicing details
- `test_the_section_renders_nothing_when_nothing_was_accepted`: template splicing details
- `test_layers_travel_on_the_workshop_data_without_being_declared_on_it`: template splicing details

`test_report_ai_sheets.py`

- `test_all_three_register_for_both_portals`: plugin registration and naming
- `test_each_plugin_has_a_static_catalog_with_sources`: plugin registration and naming
- `test_fixed_text_goes_through_the_translator`: plugin registration and naming
- `test_records_follow_the_filtered_rows_option`: plugin registration and naming
- `test_sheet_names_are_unique_short_and_legal`: plugin registration and naming
- `test_find_start_matches_quote_to_its_turn`: quote sheet contents
- `test_quotes_sheet_pairs_original_with_english_and_plays_from`: quote sheet contents
- `test_quotes_follow_the_language_and_link_options`: quote sheet contents
- `test_recordings_without_quotes_are_queued_once_per_data_version`: quote sheet contents
- `test_glossary_lists_every_sighting_with_its_link`: glossary and profile contents
- `test_profiles_carry_facts_consent_tools_processes_and_recordings`: glossary and profile contents
- `test_profiles_cap_with_a_note_and_show_thumbnails_on_request`: glossary and profile contents

`test_report_budget.py`

- `test_the_report_is_one_workbook_with_no_companion_and_no_zip`: workbook layout and formatting details
- `test_transcripts_hold_every_turn_with_its_translation_directly_beneath`: workbook layout and formatting details
- `test_speaker_names_are_bold_in_both_transcription_and_translation`: workbook layout and formatting details
- `test_transcript_links_are_one_set_per_recording`: workbook layout and formatting details
- `test_rich_strings_never_carry_an_empty_or_lone_run`: workbook layout and formatting details
- `test_a_long_cell_stops_at_a_thousand_characters_with_a_full_text_link`: workbook layout and formatting details
- `test_a_long_cell_without_a_link_still_stops_at_a_thousand_characters`: workbook layout and formatting details
- `test_everything_has_every_field_row_and_no_per_row_links`: workbook layout and formatting details
- `test_a_sheet_over_the_link_cap_writes_web_addresses_as_text_with_a_banner`: workbook layout and formatting details
- `test_a_small_sheet_under_the_cap_keeps_live_links`: workbook layout and formatting details
- `test_every_sheet_is_a_table_however_large_and_empty_sheets_too`: workbook layout and formatting details
- `test_technical_columns_go_to_one_provenance_sheet_keyed_by_sheet_and_record_id`: workbook layout and formatting details
- `test_rich_runs_never_carry_an_empty_font`: workbook layout and formatting details
- `test_every_segment_is_its_own_turn_row`: workbook layout and formatting details
- `test_the_whole_transcript_row_previews_the_dialogue_and_links_the_full_text`: workbook layout and formatting details
- `test_row_kinds_survive_in_the_writer`: workbook layout and formatting details
- `test_a_streamed_sheet_with_links_and_no_count_is_counted_then_written`: workbook layout and formatting details

`test_report_carry_forward.py`

- `test_every_carried_field_has_a_role_the_report_prints`: field role and formatting details
- `test_no_carried_field_is_a_metric`: field role and formatting details
- `test_a_carried_table_keeps_its_declared_column_widths`: field role and formatting details
- `test_a_carried_measurement_says_what_it_is_measured_in`: field role and formatting details
- `test_a_carried_photograph_is_placed`: field role and formatting details
- `test_a_carried_measurement_prints_its_unit_in_the_document`: field role and formatting details
- `test_a_carried_enum_prints_its_label_and_never_its_token`: field role and formatting details
- `test_a_carried_price_prints_as_money`: field role and formatting details
- `test_the_process_notes_reach_the_report_as_the_step_description`: field role and formatting details
- `test_compact_summary_is_the_one_template_that_drops_a_carried_field_by_tier`: template and cover layout
- `test_a_template_that_admits_every_tier_raises_no_tier_warning`: template and cover layout
- `test_the_cover_says_so_when_a_filled_cover_field_fits_nowhere`: template and cover layout
- `test_the_sanctioned_amount_is_on_the_rendered_cover_of_a_fully_filled_workshop`: template and cover layout
- `test_cover_rows_reserves_a_row_for_a_pinned_field_and_keeps_declared_order`: template and cover layout
- `test_the_three_narrow_templates_drop_carried_stages_by_section_and_not_by_accident`: template and cover layout
- `test_the_buyer_facing_catalogue_prints_the_roster_at_every_tier`: template and cover layout
- `test_the_media_annexure_carries_the_picture_and_the_words_under_it`: template and cover layout
- `test_every_template_carries_the_questionnaire_and_transcript_annexures`: template and cover layout
- `test_an_audio_clip_carried_onto_a_stage_field_reaches_the_transcript_annexure`: template and cover layout

`test_report_child_grouping.py`

- `test_material_lines_are_printed_under_the_cost_sheet_they_belong_to`: grouping layout and numbering
- `test_groups_follow_the_parents_own_order_not_the_order_the_lines_were_typed`: grouping layout and numbering
- `test_a_line_naming_no_cost_sheet_is_printed_under_a_heading_that_says_so`: grouping layout and numbering
- `test_an_orphan_heading_is_not_printed_when_every_line_names_its_sheet`: grouping layout and numbering
- `test_a_sheet_with_no_lines_of_its_own_gets_no_empty_heading`: grouping layout and numbering
- `test_a_sheet_that_has_not_synced_yet_claims_none_of_the_orphans`: grouping layout and numbering
- `test_a_sibling_collection_with_no_parent_is_left_flat_in_the_same_stage`: grouping layout and numbering
- `test_a_group_is_headed_by_the_same_words_as_the_sheet_it_belongs_to`: grouping layout and numbering
- `test_a_sheet_that_names_no_product_still_heads_its_group_readably`: grouping layout and numbering
- `test_stage_logs_and_material_usage_are_grouped_under_their_prototype`: grouping layout and numbering
- `test_an_iteration_is_grouped_under_a_prototype_declared_in_another_stage`: grouping layout and numbering
- `test_an_iteration_whose_prototype_is_missing_is_still_printed`: grouping layout and numbering
- `test_a_parent_free_stage_is_untouched_by_the_grouping`: grouping layout and numbering
- `test_every_stage_declaring_no_parent_is_listed_in_that_guard`: grouping layout and numbering
- `test_group_headings_are_numbered_beneath_the_collection_they_belong_to`: grouping layout and numbering
- `test_group_headings_carry_no_number_in_a_template_that_numbers_nothing`: grouping layout and numbering
- `test_a_group_heading_never_outranks_the_collection_it_is_part_of`: grouping layout and numbering
- `test_the_docx_shows_each_sheets_lines_under_that_sheets_heading`: grouping layout and numbering
- `test_the_pdf_shows_each_sheets_lines_under_that_sheets_heading`: grouping layout and numbering
- `test_the_pdf_bookmark_outline_carries_the_group_headings`: grouping layout and numbering

`test_report_coverage.py`

- `test_every_questionnaire_definition_is_in_the_question_bank`: question bank snapshots
- `test_the_question_bank_snapshot_is_this_portals_definitions`: question bank snapshots

`test_report_custom_section_tiers.py`

- `test_the_local_tier_ladder_is_the_registrys_own`: template tier layout
- `test_an_unrecognised_tier_token_prints_rather_than_vanishing`: template tier layout
- `test_a_standard_tier_question_is_left_out_of_a_basic_tier_template`: template tier layout
- `test_a_section_whose_every_question_is_above_the_cap_appends_no_heading_either`: template tier layout
- `test_the_count_a_section_reports_is_the_count_it_printed`: template tier layout
- `test_an_unanswered_required_question_above_the_cap_prints_no_gap_note`: template tier layout
- `test_the_completeness_scorer_still_counts_a_question_the_template_does_not_print`: template tier layout
- `test_every_advanced_template_prints_the_whole_block_exactly_as_before`: template tier layout
- `test_the_compact_summary_honours_its_own_description_for_the_designers_block_too`: template tier layout
- `test_the_loader_carries_the_designers_tier_all_the_way_to_the_page`: template tier layout

`test_report_delivery_storage_prefix.py`

- `test_terraform_grants_put_and_get_on_that_prefix_only`: source-text check of Terraform

`test_report_docx.py`

- `test_well_known_parts_carry_their_exact_content_type`: package structure details
- `test_every_part_has_a_content_type`: package structure details
- `test_relationship_ids_are_unique`: package structure details
- `test_body_ends_with_exactly_one_sectpr`: package structure details
- `test_no_two_adjacent_tables`: package structure details
- `test_adjacent_table_guard_actually_fires`: package structure details
- `test_referenced_styles_and_numbering_are_defined`: package structure details
- `test_header_and_footer_are_wired_to_the_section`: package structure details
- `test_toc_is_emitted_as_a_field_and_fields_auto_update`: package structure details
- `test_headings_carry_outline_levels_so_the_toc_can_find_them`: package structure details
- `test_entities_are_escaped_in_headings_captions_and_cells`: escaping variants of test 13
- `test_metadata_is_escaped`: escaping variants of test 13
- `test_probe_image_size_reads_png_and_jpeg`: image placement
- `test_repeated_image_is_embedded_once`: image placement
- `test_image_extension_follows_the_magic_bytes_not_the_declared_mime`: image placement
- `test_rotated_portrait_keeps_its_aspect_ratio`: image placement
- `test_image_never_exceeds_the_text_column`: image placement
- `test_image_grid_drops_columns_rather_than_shrink_past_legibility`: image placement
- `test_table_header_repeats_across_pages_and_cannot_split`: table and run formatting
- `test_table_borders_precede_layout_in_tblpr`: table and run formatting
- `test_short_row_is_padded_rather_than_dropping_cells`: table and run formatting
- `test_table_column_widths_sum_to_the_text_column`: table and run formatting
- `test_empty_cell_still_contains_a_paragraph`: table and run formatting
- `test_indic_runs_get_a_complex_script_font_and_latin_runs_do_not`: table and run formatting
- `test_restyled_runs_keep_every_property_they_were_not_restyled_for`: table and run formatting
- `test_newline_inside_a_run_becomes_a_line_break`: table and run formatting

`test_report_docx_chart.py`

- `test_every_chart_kind_becomes_a_native_chart_part`: chart construction details
- `test_the_chart_part_carries_the_chart_content_type_and_not_generic_xml`: chart construction details
- `test_a_document_with_no_chart_declares_no_chart_types`: chart construction details
- `test_chart_relationship_ids_cannot_collide_with_image_ids`: chart construction details
- `test_each_chart_part_points_at_its_own_workbook`: chart construction details
- `test_the_map_stays_a_raster`: chart construction details
- `test_the_chart_part_follows_every_schema_sequence`: chart construction details
- `test_openpyxls_own_chart_model_accepts_the_part`: chart construction details
- `test_a_doughnut_never_carries_a_data_label_position`: chart construction details
- `test_the_bar_kinds_choose_their_direction_and_the_horizontal_one_reads_downward`: chart construction details
- `test_the_literal_cache_holds_every_point`: chart construction details
- `test_the_native_chart_plots_exactly_what_the_rasteriser_would_have_drawn`: chart construction details
- `test_the_workbook_ranges_point_at_the_cells_the_workbook_actually_has`: chart construction details
- `test_a_large_value_is_never_written_in_exponent_form`: chart construction details
- `test_an_indic_category_reaches_the_chart_that_the_rasteriser_would_have_dropped`: chart construction details
- `test_the_workbook_is_byte_stable_across_renders`: chart construction details
- `test_a_chart_with_no_usable_values_keeps_its_picture`: chart construction details
- `test_the_figure_title_and_caption_are_real_text_on_both_paths`: chart construction details
- `test_a_horizontal_bar_chart_is_given_room_for_every_category`: chart construction details
- `test_a_chart_never_exceeds_the_text_column`: chart construction details
- `test_the_phone_writes_native_charts_at_all`: source-text checks of the Android writer
- `test_the_chart_constants_match`: source-text checks of the Android writer
- `test_every_constant_tag_of_a_chart_part_appears_in_the_kotlin`: source-text checks of the Android writer
- `test_the_circular_chart_tag_names_match`: source-text checks of the Android writer
- `test_every_workbook_part_appears_in_the_kotlin`: source-text checks of the Android writer
- `test_both_writers_take_the_chart_geometry_from_the_rasteriser`: source-text checks of the Android writer
- `test_both_writers_fall_back_to_the_picture_for_an_empty_series`: source-text checks of the Android writer
- `test_the_phone_never_writes_a_number_in_exponent_form`: source-text checks of the Android writer

`test_report_extras.py`

- `test_every_extra_is_an_optional_plugin_in_both_portals`: plugin catalog meta checks
- `test_every_column_source_names_a_real_field`: plugin catalog meta checks
- `test_every_extra_has_a_catalog_matching_its_sheets`: plugin catalog meta checks
- `test_sheet_keys_match_the_catalog`: plugin catalog meta checks
- `test_cover_charts`: extra sheet contents
- `test_coverage_grid_links_each_section`: extra sheet contents
- `test_completeness_sparklines_and_bars`: extra sheet contents
- `test_map_groups_by_district`: extra sheet contents
- `test_changes_first_report_lists_everything`: extra sheet contents
- `test_changes_since_last_report`: extra sheet contents
- `test_audit_names_people_and_checksums`: extra sheet contents
- `test_filtered_rows_follow_the_search`: extra sheet contents
- `test_peer_sheet_without_links`: extra sheet contents
- `test_facts_come_from_material_when_core_carries_them`: extra sheet contents
- `test_recordings_switch_to_weeks_over_long_spans`: extra sheet contents

`test_report_extras_withhold_design_workshops.py`

- `test_the_everything_sheet_keeps_design_workshops_for_a_reader_who_may_download_them`: allowed path

`test_report_figure_rasterisers.py`

- `test_a_chart_of_nothing_says_so_rather_than_drawing_an_empty_axis`: rendering edge cases and sizing
- `test_a_theme_with_unusable_colours_still_renders`: rendering edge cases and sizing
- `test_a_map_with_no_points_still_renders`: rendering edge cases and sizing
- `test_a_map_with_no_points_and_no_highlight_still_renders`: rendering edge cases and sizing
- `test_a_pin_outside_india_is_dropped_rather_than_clamped_to_the_coast`: rendering edge cases and sizing
- `test_a_state_the_geometry_cannot_tint_is_not_an_error`: rendering edge cases and sizing
- `test_a_folded_pin_carrying_a_count_renders`: rendering edge cases and sizing
- `test_a_chart_label_is_the_size_the_docx_sets_the_same_label_to`: rendering edge cases and sizing
- `test_the_two_sizing_paths_cannot_disagree`: rendering edge cases and sizing
- `test_a_legend_keeps_the_category_name_at_the_readable_size`: rendering edge cases and sizing

`test_report_figures.py`

- `test_every_figure_a_template_names_exists_in_the_catalogue`: map placement details
- `test_every_catalogued_figure_has_a_builder_method`: map placement details
- `test_the_full_templates_carry_a_map_and_a_chart_section`: map placement details
- `test_the_map_follows_the_participant_roster`: map placement details
- `test_no_state_and_no_district_means_no_map_at_all`: map placement details
- `test_a_map_with_no_points_still_renders`: map placement details
- `test_a_district_alone_is_enough_to_draw_the_map`: map placement details
- `test_a_measured_venue_fix_wins_over_the_typed_address`: map placement details
- `test_a_zero_zero_fix_falls_back_to_the_address_rather_than_the_gulf_of_guinea`: map placement details
- `test_every_roster_map_key_is_a_real_participant_field`: map placement details
- `test_the_map_reads_the_roster_row_s_own_frozen_address`: map placement details
- `test_a_live_artisan_record_never_moves_a_pin_the_roster_row_has_already_frozen`: map placement details
- `test_a_roster_row_that_states_no_address_falls_back_to_the_referenced_artisan_record`: map placement details
- `test_the_fallback_joins_the_village_before_the_district_the_way_the_row_branch_does`: map placement details
- `test_the_row_s_own_district_and_state_are_both_read_not_just_the_village`: map placement details
- `test_a_row_that_froze_a_village_but_no_state_is_placed_from_the_record_not_the_workshop`: map placement details
- `test_a_pin_dropped_on_the_artisan_s_own_place_is_drawn_where_it_was_dropped`: map placement details
- `test_a_zero_zero_subject_pin_falls_back_to_the_stated_address`: map placement details
- `test_a_surveyed_pin_on_an_unplaceable_village_is_not_counted_as_approximate`: map placement details
- `test_a_surveyed_pin_keeps_a_state_spelling_the_canonicaliser_does_not_know`: map placement details
- `test_artisans_from_one_place_fold_into_one_pin_that_counts_them`: map placement details
- `test_a_participant_who_stated_no_place_is_counted_in_the_caption_not_pinned`: map placement details
- `test_a_place_the_atlas_cannot_resolve_says_so_in_the_caption`: map placement details
- `test_the_map_tints_every_state_a_pin_landed_in_as_well_as_the_workshop_s_own`: map placement details
- `test_the_venue_sentence_names_the_place_the_record_names`: map placement details
- `test_a_section_with_no_data_emits_no_chart`: chart selection details
- `test_a_chart_with_a_zero_total_is_never_drawn`: chart selection details
- `test_one_category_is_a_number_not_a_picture`: chart selection details
- `test_the_whole_document_states_one_number_for_one_measure`: chart selection details
- `test_a_count_nobody_overrode_is_still_counted_from_the_records`: chart selection details
- `test_a_cost_head_nobody_entered_is_absent_rather_than_zero`: chart selection details
- `test_one_price_across_every_product_is_not_a_histogram`: chart selection details
- `test_price_bands_are_numbers_a_person_would_choose`: chart selection details
- `test_the_survey_is_charted_by_respondent_group`: survey and follow-up figure details
- `test_the_respondent_figure_runs_in_registry_order_not_by_count`: survey and follow-up figure details
- `test_a_group_nobody_surveyed_is_absent_rather_than_zero`: survey and follow-up figure details
- `test_a_respondent_group_this_build_has_never_heard_of_is_still_plotted`: survey and follow-up figure details
- `test_a_response_with_no_group_is_counted_in_the_caption_not_dropped_in_silence`: survey and follow-up figure details
- `test_responses_the_summary_counts_but_nobody_entered_are_named_in_the_caption`: survey and follow-up figure details
- `test_a_stated_count_below_the_rows_entered_is_not_reported_as_missing_work`: survey and follow-up figure details
- `test_a_survey_nobody_filled_in_draws_no_figure_at_all`: survey and follow-up figure details
- `test_one_respondent_group_is_a_number_not_a_picture`: survey and follow-up figure details
- `test_what_buyers_would_pay_is_a_different_figure_from_what_the_workshop_charges`: survey and follow-up figure details
- `test_the_price_figure_states_how_many_respondents_actually_named_a_price`: survey and follow-up figure details
- `test_a_money_value_arrives_as_a_string_and_is_still_banded_as_a_number`: survey and follow-up figure details
- `test_an_unpriced_survey_draws_the_group_figure_and_no_price_figure`: survey and follow-up figure details
- `test_both_survey_figures_are_placed_by_the_stage_section_not_by_a_template_edit`: survey and follow-up figure details
- `test_the_follow_up_line_runs_in_registry_order_not_alphabetical_order`: survey and follow-up figure details
- `test_an_interval_that_has_not_been_visited_yet_is_absent_not_zero`: survey and follow-up figure details
- `test_a_figure_is_drawn_at_most_once_per_document`: survey and follow-up figure details
- `test_a_chart_section_with_nothing_to_show_prints_no_heading_either`: survey and follow-up figure details
- `test_a_ref_to_an_artisan_pulls_that_artisan_s_photograph`: photograph placement and captions
- `test_the_photograph_is_captioned_with_the_record_s_name_not_the_field_s_label`: photograph placement and captions
- `test_a_ref_to_a_documented_product_pulls_the_catalogue_photograph`: photograph placement and captions
- `test_a_borrowed_photograph_is_captioned_with_the_name_the_row_froze`: photograph placement and captions
- `test_every_photographable_record_can_be_captioned_from_the_name_its_row_froze`: photograph placement and captions
- `test_a_borrowed_photograph_still_falls_back_to_the_record_s_own_name`: photograph placement and captions
- `test_the_designer_s_own_photographs_come_before_the_borrowed_one`: photograph placement and captions
- `test_a_hydrated_photograph_is_not_printed_twice`: photograph placement and captions
- `test_a_reference_with_no_photograph_places_nothing`: photograph placement and captions
- `test_a_ref_whose_record_never_loaded_is_not_an_error`: photograph placement and captions
- `test_a_template_that_excludes_photographs_places_no_referenced_one_either`: photograph placement and captions
- `test_the_media_annexure_gathers_the_referenced_photographs_too`: photograph placement and captions
- `test_rich_text_reaches_the_document_with_its_marks`: rich text formatting
- `test_a_rich_text_list_becomes_one_list_block_not_five`: rich text formatting
- `test_rich_text_in_a_key_value_cell_keeps_its_marks`: rich text formatting
- `test_an_empty_rich_value_prints_nothing_at_all`: rich text formatting
- `test_a_plain_string_under_a_promoted_field_still_prints`: rich text formatting
- `test_a_promoted_tools_box_prints_names_for_ids_and_keeps_what_was_typed`: rich text formatting
- `test_reference_ids_finds_only_the_external_models`: reference resolution helpers
- `test_reference_ids_of_an_empty_record_is_empty`: reference resolution helpers
- `test_reference_ids_follows_a_record_backed_multi_enum_as_well_as_a_ref`: reference resolution helpers
- `test_a_referenced_record_states_its_village_before_its_free_text_place`: reference resolution helpers
- `test_a_referenced_record_falls_back_to_its_free_text_place`: reference resolution helpers
- `test_a_required_reference_to_a_deleted_row_is_not_counted_as_recorded`: reference resolution helpers
- `test_a_reference_that_still_resolves_is_still_counted`: reference resolution helpers
- `test_a_text_field_holding_a_bare_record_id_prints_nothing_rather_than_the_id`: reference resolution helpers

`test_report_history.py`

- `test_every_export_comes_back_newest_first_with_the_facts_that_identify_the_file`: history contents and ordering
- `test_the_generation_number_counts_from_the_first_file_ever_and_not_from_the_window`: history contents and ordering
- `test_the_generation_numbers_are_one_based_and_oldest_first_when_nothing_is_cut`: history contents and ordering
- `test_an_export_whose_author_has_been_deleted_names_nobody_rather_than_guessing`: history contents and ordering
- `test_the_timeline_carries_the_timestamps_no_other_endpoint_exposes`: history contents and ordering
- `test_a_deleted_row_is_in_the_timeline_because_deleting_a_cost_line_is_a_change`: history contents and ordering
- `test_the_current_scores_travel_with_the_history_and_exclude_deleted_rows`: history contents and ordering
- `test_the_workshop_header_carries_its_own_last_write`: history contents and ordering
- `test_the_server_states_its_own_clock`: history contents and ordering
- `test_a_capped_timeline_says_so_rather_than_stopping_quietly`: history contents and ordering
- `test_a_workshop_that_does_not_exist_is_a_404_not_an_empty_history`: history contents and ordering

`test_report_i18n.py`

- `test_required_keys_exist_in_both_locales`: wording and script checks
- `test_hindi_is_devanagari`: wording and script checks
- `test_generated_descriptions_follow_patterns`: wording and script checks
- `test_a_recording_with_no_speech_has_its_own_label_in_both_locales`: wording and script checks
- `test_translator_contract`: wording and script checks
- `test_every_registered_sheet_and_column_has_hindi`: wording and script checks
- `test_every_literal_key_in_report_code_has_hindi`: wording and script checks

`test_report_map_assets.py`

- `test_the_geometry_is_inside_the_python_package`: asset location meta checks
- `test_the_packaged_copy_is_the_clients_copy_byte_for_byte`: asset location meta checks

`test_report_model.py`

- `test_clean_text_normalises_line_endings`: text cleaning variants
- `test_clean_text_keeps_astral_plane`: text cleaning variants
- `test_clean_text_none_is_empty_not_the_word_none`: text cleaning variants
- `test_clean_text_bool_reads_as_yes_no`: text cleaning variants
- `test_clean_text_numbers_stringify`: text cleaning variants
- `test_split_by_script_separates_latin_from_indic`: script splitting helpers
- `test_split_by_script_keeps_indic_digits_with_their_script`: script splitting helpers
- `test_split_by_script_back_fills_leading_punctuation`: script splitting helpers
- `test_split_by_script_does_not_split_on_currency_or_digits`: script splitting helpers
- `test_split_by_script_empty`: script splitting helpers
- `test_dominant_script_ignores_latin_padding`: script splitting helpers
- `test_runs_of_cleans_and_splits`: script splitting helpers
- `test_runs_of_blank_is_no_runs`: script splitting helpers
- `test_table_column_widths_must_sum_to_100`: block model helpers
- `test_table_column_widths_accept_rounding_slack`: block model helpers
- `test_table_with_no_columns_is_allowed`: block model helpers
- `test_image_rotation_swaps_display_dimensions`: block model helpers
- `test_image_aspect_never_zero_or_raising`: block model helpers
- `test_heading_numbers_reset_hierarchically`: block model helpers
- `test_heading_bookmarks_are_unique_and_word_legal`: block model helpers
- `test_unnumbered_heading_has_no_number`: block model helpers
- `test_para_skips_blank_values`: block model helpers
- `test_para_splits_on_blank_line`: block model helpers
- `test_bullets_drop_empty_items_and_whole_block_when_all_empty`: block model helpers
- `test_key_values_skip_empty_pairs_by_default`: block model helpers
- `test_key_values_can_keep_empties`: block model helpers
- `test_build_freezes_and_collects_images`: block model helpers
- `test_collect_images_includes_cover_art`: block model helpers
- `test_builder_warnings_are_cleaned`: block model helpers
- `test_para_style_and_align_pass_through`: block model helpers

`test_report_offline_parity.py`

- `test_the_fixture_reaches_the_branches_it_exists_to_reach`: fixture coverage meta check

`test_report_options_matrix.py`

- `test_ticking_everything_yields_every_sheet_and_extra`: default and label variants
- `test_the_default_report_ticks_every_sheet_and_every_extra`: default and label variants
- `test_dialog_labels_are_the_names_in_the_workbook`: default and label variants
- `test_the_switches_round_trip`: default and label variants

### Kept

- `test_report_ai_layers.py`: KEEP 2: an unaccepted machine layer never reaches the report; KEEP 1: a withheld layer loses its recording's content in the report; KEEP 2: the annexure appears only when asked and carries the accepted layer; 5 of 35 tests kept
- `test_report_ai_sheets.py`: KEEP 1: quotes are queued only with the flag, consent and translation switched on; 2 of 14 tests kept
- `test_report_budget.py`: KEEP 2: the default report keeps its budgets and opens without repair; KEEP 2: data rows carry no formulas and the link cap holds across sheets; KEEP 2: a production-sized report keeps every budget, run by its own CI job; 5 of 22 tests kept
- `test_report_carry_forward.py`: KEEP 2: every carried field reaches the document and enums carry nameable tokens; 2 of 21 tests kept
- `test_report_child_grouping.py`: KEEP 2: every recorded line prints exactly once, under its own sheet; 2 of 22 tests kept
- `test_report_coverage.py`: KEEP 2: every model and field is exported or excluded and the audit is current; KEEP 1: secrets never reach a sheet; 5 of 7 tests kept
- `test_report_custom_section_tiers.py`: KEEP 2: a caller with no tier loses nothing from the report; 1 of 11 tests kept
- `test_report_delivery_storage_prefix.py`: KEEP 1: report deliveries are stored under the private prefix; 1 of 2 tests kept
- `test_report_docx.py`: KEEP 2: every block survives a round trip and every relationship resolves; KEEP 2: entities are escaped and illegal code points never reach the document; KEEP 2: unloadable or non-image bytes are dropped, never embedded or fatal; 6 of 32 tests kept
- `test_report_docx_chart.py`: KEEP 2: chart parts are well formed, resolve, embed a real workbook and escape entities; 4 of 32 tests kept
- `test_report_extras.py`: KEEP 1: the everything sheet keeps secrets out; KEEP 1: the peer sheet appears only when switched on; 2 of 17 tests kept
- `test_report_extras_withhold_design_workshops.py`: KEEP 6: the everything sheet leaves out design workshops the reader may not download; 1 of 2 tests kept
- `test_report_figure_rasterisers.py`: KEEP 2: zero totals and unparseable values never crash an export; 2 of 12 tests kept
- `test_report_figures.py`: KEEP 1: the buyer catalogue never prints the cost breakdown; KEEP 2: bad numbers and missing references never break the export; KEEP 2: rich text and record ids never print as raw data; 6 of 83 tests kept
- `test_report_history.py`: KEEP 1: strangers get a 404 and reading the history writes nothing; 2 of 13 tests kept
- `test_report_i18n.py`: KEEP 2: every Hindi key exists, placeholders match and sheet names are legal; 3 of 10 tests kept
- `test_report_map_assets.py`: KEEP 5: the map finds its packaged geometry and still renders without it; 2 of 4 tests kept
- `test_report_model.py`: KEEP 2: lone surrogates and control characters never reach a report; 2 of 32 tests kept
- `test_report_offline_parity.py`: KEEP 3: the offline report fixtures and gazetteer match what the server builds; 2 of 3 tests kept
- `test_report_options_matrix.py`: KEEP 2: every ticked sheet and extra round-trips, through the worker and with filters; 4 of 8 tests kept

## Data report, exports, packs, schedules and shares

34 files and 417 tests before; 31 files and 114 tests after.

### Deleted files

- `test_ministry_pack_pdf.py`: ministry pack PDF layout (3 tests)
- `test_report_parity.py`: source-text comparison of Python and Kotlin renderer constants (42 tests)
- `test_report_theme.py`: colours and palettes (15 tests)

### Deleted tests

`test_data_report_bounds.py`

- `test_the_json_preview_cuts_each_sheet_and_says_how_many_rows_the_download_has`: preview cut details
- `test_one_build_serves_the_preview_every_search_the_csv_and_the_xlsx`: build caching, performance
- `test_concurrent_asks_for_one_folder_share_one_build`: build caching, performance
- `test_new_data_rebuilds_the_report`: build caching, performance
- `test_trimming_the_heap_never_fails_a_request`: heap trimming
- `test_malloc_trim_is_only_looked_for_on_linux`: heap trimming

`test_data_report_db.py`

- `test_ten_root_reports_keep_statements_and_memory_flat`: statement counts and memory, performance

`test_data_report_go.py`

- `test_both_report_routers_are_mounted`: router mount
- `test_an_unknown_kind_is_404`: 404 and type details
- `test_go_media_json_names_the_real_media_type`: 404 and type details

`test_data_report_go_db.py`

- `test_open_answers_404_for_a_record_that_does_not_exist`: 404 variants

`test_data_report_options.py`

- `test_stored_options_keep_only_the_known_choices`: option effect details covered by test_report_options_matrix
- `test_file_name_is_a_plain_leaf_ending_in_xlsx`: option effect details covered by test_report_options_matrix
- `test_original_answers_drop_the_english_columns`: option effect details covered by test_report_options_matrix
- `test_english_answers_drop_the_original_where_an_english_twin_exists`: option effect details covered by test_report_options_matrix
- `test_links_off_drops_url_columns_and_keeps_the_cap_note`: option effect details covered by test_report_options_matrix
- `test_filtered_rows_keep_only_matches_without_the_preview_cap`: option effect details covered by test_report_options_matrix
- `test_sheets_pick_by_name_in_any_case`: option effect details covered by test_report_options_matrix

`test_data_report_paging.py`

- `test_the_first_page_without_an_offset_is_unchanged`: first-page and cap-note details
- `test_a_cap_note_rides_only_on_the_first_and_last_pages`: first-page and cap-note details

`test_data_report_parity.py`

- `test_portal_differences_come_from_config_only`: source-text check of portal config

`test_data_report_share.py`

- `test_url_and_address_hash`: token and option helpers
- `test_expiry_days_accept_the_range`: token and option helpers
- `test_options_keep_only_known_keys`: token and option helpers
- `test_live_states`: token and option helpers
- `test_user_agent_is_trimmed`: token and option helpers
- `test_media_by_type_counts_in_fixed_order`: snapshot chart contents
- `test_recordings_per_day_fill_gaps`: snapshot chart contents
- `test_recordings_per_week_past_two_months`: snapshot chart contents
- `test_recordings_chart_without_recordings`: snapshot chart contents
- `test_section_completion_and_coverage`: snapshot chart contents
- `test_coverage_without_answers_is_unknown`: snapshot chart contents
- `test_public_payload_merges_expiry`: snapshot chart contents
- `test_cover_chart_specs_become_snapshot_charts`: snapshot chart contents
- `test_routes_are_registered`: route registration

`test_dw_report_truncation.py`

- `test_the_note_is_in_the_file_and_not_only_on_the_screen`: truncation note variants
- `test_a_table_whose_rows_all_fell_past_the_cap_still_gets_its_tab`: truncation note variants
- `test_the_overview_counts_rows_the_workbook_could_not_carry`: truncation note variants
- `test_the_counts_are_taken_over_the_same_predicate_as_the_rows`: truncation note variants
- `test_an_untruncated_report_is_flagged_nowhere_and_counts_what_it_holds`: truncation note variants
- `test_sheets_built_from_a_hand_made_bundle_still_count_their_own_rows`: truncation note variants
- `test_no_design_workshop_sheet_shares_a_name_with_a_record_sheet`: truncation note variants

`test_export_manifest_tree.py`

- `test_their_own_photographs_are_emitted_and_counted`: filing and signing variants
- `test_an_unlinked_artisans_records_nest_under_them_rather_than_scattering`: filing and signing variants
- `test_a_record_whose_artisan_is_filed_under_a_workshop_still_uses_the_flat_bucket`: filing and signing variants
- `test_a_media_row_with_no_url_is_signed_from_its_object_key`: filing and signing variants
- `test_a_skipped_row_does_not_push_the_next_file_to_a_numbered_name`: filing and signing variants
- `test_every_capped_read_carries_a_total_order`: filing and signing variants
- `test_a_photograph_whose_process_step_was_deleted_is_filed_rather_than_discarded`: filing and signing variants
- `test_a_photograph_whose_step_is_alive_stays_under_its_process`: filing and signing variants
- `test_a_detached_row_with_no_url_still_goes_through_the_signing_fallback`: filing and signing variants
- `test_an_unaddressable_detached_row_is_counted_by_skippedMedia`: filing and signing variants
- `test_an_all_data_owner_export_does_get_the_detached_file`: filing and signing variants
- `test_the_workshop_gets_a_folder_with_its_own_details`: workshop folder layout
- `test_stage_rows_are_written_under_the_stage_that_owns_them`: workshop folder layout
- `test_only_stages_that_hold_something_get_a_folder`: workshop folder layout
- `test_a_stage_photograph_is_filed_under_the_stage_that_cites_it`: workshop folder layout
- `test_a_loose_upload_lands_in_the_workshop_folder_and_not_in_detached`: workshop folder layout
- `test_the_designers_own_questions_are_named_as_absent`: notice wording
- `test_a_professor_gets_a_sentence_rather_than_a_silently_smaller_archive`: notice wording
- `test_nothing_is_said_to_an_account_that_cannot_see_this_data_at_all`: notice wording
- `test_a_formatted_answer_is_written_as_prose`: prose formatting
- `test_plain_prose_is_written_exactly_as_before`: prose formatting

`test_feedback_paging.py`

- `test_the_body_is_still_a_bare_array`: shape variants
- `test_the_last_page_is_not_reported_as_truncated`: shape variants
- `test_a_page_beyond_the_end_is_empty_and_honest`: shape variants
- `test_a_short_answer_to_a_parameterless_caller_is_logged_at_error`: logging
- `test_a_caller_that_asked_for_a_page_is_not_logged_at_error`: logging

`test_manifest_stream.py`

- `test_an_entry_whose_text_contains_newlines_still_occupies_one_line`: stream encoding details
- `test_non_ascii_is_sent_as_itself_not_as_escapes`: stream encoding details
- `test_the_counts_and_the_flag_arrive_before_the_body`: stream encoding details
- `test_the_entries_are_released_as_they_are_encoded`: stream encoding details
- `test_the_default_response_is_still_the_json_object`: stream encoding details
- `test_the_streamed_manifest_reports_truncation_in_its_header`: header details
- `test_the_skipped_media_count_is_not_lost_with_the_wrapper`: header details

`test_ministry_pack_sheets.py`

- `test_periods_labels_and_financial_years`: period, label and layout details
- `test_scheme_keys_are_the_six_kinds_then_unstated`: period, label and layout details
- `test_a_sheet_per_register_with_summary_first`: period, label and layout details
- `test_counts_come_from_real_timestamps_inside_the_period`: period, label and layout details
- `test_the_scrub_matches_labels_when_a_sheet_has_no_keys`: period, label and layout details
- `test_draft_and_in_progress_workshops_are_in_the_register_without_stage_answers`: period, label and layout details
- `test_unstated_is_labelled_and_reads_from_a_null_kind`: period, label and layout details
- `test_truncation_and_month_to_date_are_written_into_the_summary`: period, label and layout details
- `test_the_scope_sentence_names_the_scheme`: period, label and layout details
- `test_by_state_puts_the_biggest_first_and_unnamed_last`: period, label and layout details

`test_report_pack_hindi.py`

- `test_a_hindi_summary_draws_devanagari_in_the_bundled_noto_face`: Hindi wording, fonts and shaping
- `test_the_summary_stays_english_by_default`: Hindi wording, fonts and shaping
- `test_canvas_strings_switch_to_the_script_face`: Hindi wording, fonts and shaping
- `test_hindi_dates_name_the_month_in_hindi`: Hindi wording, fonts and shaping
- `test_the_pack_reads_its_locale_from_the_report_options`: Hindi wording, fonts and shaping
- `test_a_hindi_share_link_carries_hindi_labels`: Hindi wording, fonts and shaping
- `test_a_share_link_is_english_by_default`: Hindi wording, fonts and shaping
- `test_every_share_label_has_hindi`: Hindi wording, fonts and shaping
- `test_devanagari_is_shaped_when_harfbuzz_is_installed`: Hindi wording, fonts and shaping
- `test_the_pack_readme_is_written_in_the_report_language`: Hindi wording, fonts and shaping
- `test_a_hindi_live_link_url_carries_its_language`: Hindi wording, fonts and shaping
- `test_a_full_pack_summary_builds_shaped_with_harfbuzz`: Hindi wording, fonts and shaping
- `test_words_never_mix_fonts_so_harfbuzz_can_shape_them`: Hindi wording, fonts and shaping

`test_report_pack_units.py`

- `test_the_summary_pdf_parses_and_carries_every_section`: summary layout and helper details
- `test_a_questionnaire_with_many_sections_runs_its_bars_onto_the_next_page`: summary layout and helper details
- `test_an_empty_folder_still_makes_a_summary`: summary layout and helper details
- `test_indic_text_is_drawn_in_its_own_face`: summary layout and helper details
- `test_human_sizes`: summary layout and helper details
- `test_the_pack_streams_in_pieces_rather_than_one_blob`: summary layout and helper details
- `test_disposition_names_and_portal_title`: summary layout and helper details
- `test_transcript_candidates_prefer_the_recording_name`: summary layout and helper details
- `test_section_bars_count_each_state`: summary layout and helper details
- `test_quotes_come_from_the_quotes_helper_when_the_builder_hands_back_a_context`: summary layout and helper details

`test_report_pdf.py`

- `test_a_document_with_no_headings_still_renders_its_contents_page`: heading and run formatting
- `test_a_table_header_is_made_bold_without_acquiring_an_underline`: heading and run formatting
- `test_a_table_header_keeps_the_script_that_decides_its_typeface`: heading and run formatting
- `test_an_italic_quote_keeps_its_script_underline_and_strike`: heading and run formatting
- `test_every_indic_script_can_reach_a_face_of_its_own`: font coverage details
- `test_the_symbol_bucket_leads_with_a_face_that_carries_dingbats`: font coverage details
- `test_a_face_that_cannot_draw_the_rupee_sign_says_so`: font coverage details
- `test_a_font_this_process_cannot_inspect_is_not_reported_as_missing`: font coverage details
- `test_the_designer_is_told_before_they_attach_the_file`: font coverage details

`test_report_pdf_pagination.py`

- `test_a_cell_taller_than_the_page_is_not_drawn_off_the_bottom_of_it`: pagination layout
- `test_an_over_tall_cell_does_not_cost_a_blank_page`: pagination layout
- `test_no_heading_is_left_alone_at_the_foot_of_a_page`: pagination layout
- `test_a_figure_title_stays_on_the_page_with_its_picture`: pagination layout
- `test_a_long_contents_entry_stays_inside_the_text_column`: pagination layout
- `test_a_contents_entry_that_wraps_prints_the_page_its_section_is_on`: pagination layout
- `test_a_long_running_head_and_foot_stay_on_the_sheet`: pagination layout
- `test_a_running_line_too_long_for_the_margin_drops_the_same_end_at_both_edges`: pagination layout
- `test_a_figure_title_taller_than_the_page_does_not_take_the_lock_with_it`: pagination layout
- `test_the_cover_is_still_exactly_one_page`: pagination layout
- `test_a_callout_longer_than_a_page_is_continued_rather_than_overrun`: pagination layout
- `test_a_photo_caption_longer_than_a_page_is_continued_in_its_own_column`: pagination layout

`test_report_questionnaire_annexure.py`

- `test_every_template_carries_the_questionnaire_annexure`: annexure layout and wording
- `test_the_annexure_sits_before_the_transcripts_in_every_template`: annexure layout and wording
- `test_the_provenance_names_the_questionnaire_and_its_version`: annexure layout and wording
- `test_nothing_attached_appends_nothing_at_all`: annexure layout and wording
- `test_an_attached_but_unanswered_questionnaire_prints_no_heading_and_warns_instead`: annexure layout and wording
- `test_a_retired_required_question_nobody_answered_prints_no_row_at_all`: annexure layout and wording
- `test_the_interviewers_note_prints_with_the_answer_it_belongs_to`: annexure layout and wording
- `test_each_section_of_the_form_is_labelled_and_no_two_tables_are_adjacent`: annexure layout and wording
- `test_the_page_break_is_the_sections_to_give_and_not_the_modules_to_assume`: annexure layout and wording
- `test_a_runaway_sitting_is_truncated_and_the_document_says_where_it_stopped`: annexure layout and wording
- `test_a_sitting_with_no_respondent_name_is_still_titled_by_something_a_reader_can_use`: annexure layout and wording
- `test_a_formatted_answer_prints_its_prose`: rich text variants
- `test_a_multi_paragraph_answer_keeps_both_paragraphs`: rich text variants
- `test_plain_prose_is_untouched`: rich text variants
- `test_an_empty_document_counts_as_unanswered`: rich text variants
- `test_a_formatted_answer_is_counted_as_one`: rich text variants

`test_report_render_parity.py`

- `test_the_running_furniture_of_one_report_is_on_the_sheet_in_both_files`: pagination and furniture layout
- `test_both_files_number_their_pages_out_of_the_same_total`: pagination and furniture layout
- `test_the_pdf_draws_exactly_as_many_pages_as_it_measured`: pagination and furniture layout

`test_report_rich_text_fields.py`

- `test_a_rich_value_flattens_to_readable_prose_with_its_list_markers`: rich text formatting
- `test_a_field_promoted_from_long_text_still_prints_the_prose_already_stored`: rich text formatting
- `test_an_empty_rich_document_prints_nothing_rather_than_an_empty_shape`: rich text formatting
- `test_rich_text_reaches_the_document_with_its_marks_intact`: rich text formatting
- `test_consecutive_list_items_become_one_list_block`: rich text formatting
- `test_a_heading_inside_the_prose_arrives_as_a_heading_block`: rich text formatting
- `test_a_rich_paragraph_keeps_the_alignment_the_designer_chose`: rich text formatting
- `test_an_empty_optional_rich_field_writes_no_blocks_at_all`: rich text formatting
- `test_an_unfilled_required_rich_narrative_field_still_says_not_recorded`: rich text formatting
- `test_rich_text_in_a_table_cell_keeps_its_marks`: rich text formatting
- `test_rich_text_in_a_key_value_grid_keeps_its_marks`: rich text formatting
- `test_an_unfilled_required_rich_field_still_says_not_recorded`: rich text formatting

`test_report_schedules_db.py`

- `test_a_new_schedule_does_not_send_until_its_next_occurrence`: timing and mail detail
- `test_the_queued_mail_carries_the_workbook_and_unsubscribe_header`: timing and mail detail

`test_report_schedules_unit.py`

- `test_the_latest_monday_slot_in_india_is_0230_utc`: time-zone arithmetic variants
- `test_before_the_hour_the_slot_is_last_week`: time-zone arithmetic variants
- `test_the_slot_lands_on_the_local_weekday_not_the_utc_one`: time-zone arithmetic variants
- `test_every_weekday_gives_a_slot_on_that_local_day`: time-zone arithmetic variants
- `test_a_london_slot_follows_summer_time`: time-zone arithmetic variants
- `test_the_next_slot_across_a_clock_change_keeps_the_local_hour`: time-zone arithmetic variants
- `test_the_next_run_of_a_due_schedule_is_now`: time-zone arithmetic variants
- `test_the_schedule_shape`: shape, labels and naming
- `test_labels_name_other_zones`: shape, labels and naming
- `test_options_keep_the_report_choices_and_switches`: shape, labels and naming
- `test_the_file_name_comes_from_the_report_response`: shape, labels and naming
- `test_the_storage_key_sits_under_the_schedule`: shape, labels and naming
- `test_size_words`: shape, labels and naming
- `test_the_attached_mail_points_at_the_view_and_carries_unsubscribe`: mail composition
- `test_a_large_file_is_linked_not_attached`: mail composition
- `test_the_mail_needs_its_token`: mail composition
- `test_the_raw_message_carries_the_workbook`: mail composition

`test_report_settings.py`

- `test_table_of_contents_can_be_turned_off`: section toggles
- `test_media_annexure_can_be_turned_off`: section toggles
- `test_completeness_annexure_can_be_turned_off`: section toggles
- `test_turning_a_section_on_that_the_template_has_not_got_says_so`: section toggles
- `test_excluded_stages_removes_exactly_those_stages`: section toggles
- `test_an_unknown_excluded_stage_is_ignored_rather_than_fatal`: section toggles
- `test_number_headings_reaches_the_headings`: section toggles
- `test_photo_columns_reaches_every_section`: section toggles
- `test_photo_columns_is_clamped_rather_than_trusted`: section toggles
- `test_photographs_on_does_not_force_photos_into_a_section_that_excludes_them`: section toggles
- `test_the_request_beats_the_saved_setting`: section toggles
- `test_absent_settings_leave_the_template_identical`: section toggles
- `test_a_setting_nobody_answered_changes_nothing`: section toggles
- `test_render_report_accepts_the_page_size_header_and_footer_overrides`: rendering options
- `test_render_report_survives_a_page_size_it_does_not_recognise`: rendering options
- `test_render_report_needs_no_options_at_all`: rendering options
- `test_the_chosen_typeface_reaches_the_docx`: rendering options
- `test_a_pdf_says_so_rather_than_quietly_using_another_face`: rendering options
- `test_no_typeface_chosen_means_no_warning_and_no_change`: rendering options
- `test_an_unknown_typeface_is_ignored_rather_than_guessed`: rendering options
- `test_a_missing_map_is_not_reported_as_a_missing_photograph`: rendering options
- `test_a_photograph_that_did_not_arrive_is_still_called_a_photograph`: rendering options
- `test_the_stage_20_template_picker_actually_chooses_the_template`: cover details
- `test_a_template_id_this_build_does_not_know_is_ignored_rather_than_obeyed`: cover details
- `test_the_organisation_line_is_printed_above_the_title_as_its_help_says`: cover details
- `test_the_letterhead_reaches_the_cover_and_is_bounded`: cover details
- `test_the_addressee_and_the_submission_date_are_on_the_cover`: cover details
- `test_either_half_of_the_submission_line_stands_alone`: cover details
- `test_the_uploaded_logo_reaches_the_cover`: cover details
- `test_a_workshop_that_never_opened_stage_20_gets_the_cover_it_always_got`: cover details

`test_report_sketch_prototype_mapping.py`

- `test_the_source_photograph_of_a_sketch_is_printed_as_a_picture`: placement and layout
- `test_the_traced_line_art_is_named_in_the_document_and_never_placed_as_a_picture`: placement and layout
- `test_the_3d_model_is_named_in_the_document_and_never_placed_as_a_picture`: placement and layout
- `test_the_turntable_is_the_one_prototype_attachment_that_prints_as_pictures`: placement and layout
- `test_the_two_stages_are_carried_by_the_three_templates_that_print_the_whole_workshop`: placement and layout
- `test_the_two_stages_are_printed_as_cards_so_every_row_can_carry_its_own_photograph`: placement and layout
- `test_the_designers_arrangement_is_the_order_the_report_prints_them_in`: placement and layout
- `test_the_document_says_who_settled_the_order_and_when`: placement and layout
- `test_a_media_field_of_either_entity_is_never_a_table_column`: placement and layout

`test_report_thumbnails.py`

- `test_a_portal_thumbnail_is_reused_without_rendering`: caching paths
- `test_a_picture_without_a_thumbnail_gets_one_made_and_cached_for_the_app`: caching paths

`test_report_tool_owners.py`

- `test_a_tool_names_its_head_then_its_links_once_each`: ordering and count display
- `test_the_completeness_sheet_counts_tool_files_for_the_head_and_the_links`: ordering and count display

`test_report_worker.py`

- `test_the_report_routes_never_call_the_builder`: import-graph sweeps
- `test_the_api_side_of_the_queue_never_touches_the_builder`: import-graph sweeps
- `test_the_pack_route_enqueues_a_pack_job`: pack, sweep and lane scheduling details
- `test_the_sweep_removes_files_older_than_a_day`: pack, sweep and lane scheduling details
- `test_the_lane_sends_scheduled_reports_only_when_no_download_waits`: pack, sweep and lane scheduling details

`test_report_xlsx.py`

- `test_every_transcript_segment_has_its_translation_row_right_after`: option and link details covered by test_report_options_matrix
- `test_links_are_durable_portal_urls_and_bulk_banners_name_a_bundle`: option and link details covered by test_report_options_matrix
- `test_links_off_drops_link_columns_and_banners`: option and link details covered by test_report_options_matrix
- `test_answers_original_and_english_keep_only_their_rows`: option and link details covered by test_report_options_matrix
- `test_filtered_rows_follow_the_search`: option and link details covered by test_report_options_matrix
- `test_sheet_choice_keeps_only_the_chosen_sheets`: option and link details covered by test_report_options_matrix
- `test_hindi_report_translates_fixed_text`: formatting, translation and layout
- `test_status_cells_are_coloured_by_conditional_format`: formatting, translation and layout
- `test_print_setup_and_frozen_header`: formatting, translation and layout
- `test_dictionary_describes_every_column_of_every_sheet`: formatting, translation and layout
- `test_thumbnails_go_in_as_pictures_when_asked`: formatting, translation and layout
- `test_cover_charts_become_native_charts`: formatting, translation and layout
- `test_libreoffice_opens_a_large_report_without_repair`: formatting, translation and layout
- `test_links_build_the_documented_portal_routes`: formatting, translation and layout
- `test_a_production_shaped_report_with_no_filter_has_rows_on_every_record_sheet`: formatting, translation and layout
- `test_answers_recorded_as_audio_appear_with_their_english_underneath`: formatting, translation and layout

### Parametrize lists cut down

- `test_data_report_share.py::test_expiry_days_refuse_out_of_range`: 6 to 3 cases
- `test_report_schedules_unit.py::test_hour_is_checked`: 4 to 3 cases
- `test_report_schedules_unit.py::test_weekday_is_checked`: 6 to 3 cases

### Kept

- `test_data_report_bounds.py`: KEEP 1: the media query never reads transcripts and the sheet prints only what it was handed; KEEP 5: reports queue, refuse a full queue and release it after a failure; 5 of 11 tests kept
- `test_data_report_db.py`: KEEP 2: the xlsx gets every row; 1 of 2 tests kept
- `test_data_report_go.py`: KEEP 1: report links need sign-in and follow the media URL rule; 4 of 7 tests kept
- `test_data_report_go_db.py`: KEEP 1: a viewer without dataset access gets only what they can see; 1 of 2 tests kept
- `test_data_report_options.py`: KEEP 3: report options refuse nonsense with a 422; KEEP 2: the xlsx follows the options; 3 of 10 tests kept
- `test_data_report_paging.py`: KEEP 5: the preview and a search page to the last row; 2 of 4 tests kept
- `test_data_report_parity.py`: KEEP 3: every shared data-report file matches and is listed in both portals; 3 of 4 tests kept
- `test_data_report_share.py`: KEEP 1: share tokens are unguessable and expiries bounded; KEEP 1: withheld transcripts never count and snapshots carry numbers only; 4 of 18 tests kept
- `test_data_report_share_db.py`: KEEP 1: share links carry no transcript text, expire, show only the creator's view and stop when the owner is barred; 4 of 4 tests kept
- `test_dw_report_truncation.py`: KEEP 2: a cut sheet says so and the index reports true counts; 2 of 9 tests kept
- `test_export_manifest_tree.py`: KEEP 2: every artisan and record is filed exactly once in the export; KEEP 2: signing failures and unaddressable rows are counted, never dropped; KEEP 1: subset grantees and owner exports never receive files outside their grant; KEEP 2: rows this build cannot describe are named rather than dropped; 10 of 31 tests kept
- `test_feedback_paging.py`: KEEP 1: the feedback read is bounded and the caller cannot lift the ceiling; KEEP 5: a short page says so; 3 of 8 tests kept
- `test_manifest_stream.py`: KEEP 2: the streamed manifest is whole, matches the JSON and refuses an unauthorised caller first; KEEP 3: an old client gets the JSON object; 4 of 11 tests kept
- `test_ministry_pack_sheets.py`: KEEP 1: the ministry pack scrubs identity, contacts, links and twelve-digit numbers; KEEP 2: soft-deleted workshops are excluded; KEEP 2: the workbook opens cleanly; 6 of 16 tests kept
- `test_report_pack_db.py`: KEEP 1: the report pack holds its parts and is permission checked; 2 of 2 tests kept
- `test_report_pack_hindi.py`: KEEP 2: a shaping failure never breaks the PDF; 1 of 14 tests kept
- `test_report_pack_units.py`: KEEP 2: the pack holds its parts, never wraps a failed workbook, refuses bad options and delivers only after streaming; 4 of 14 tests kept
- `test_report_pdf.py`: KEEP 2: the contents page numbers match the pages; KEEP 5: the runtime image installs the report fonts; 2 of 11 tests kept
- `test_report_pdf_pagination.py`: KEEP 2: splitting an over-tall cell keeps every word; 1 of 13 tests kept
- `test_report_questionnaire_annexure.py`: KEEP 2: answers reach the generated report; KEEP 2: reworded and blank required questions print honestly; KEEP 2: capped sittings are counted, never dropped; KEEP 2: a formatted answer never prints as raw JSON; 6 of 22 tests kept
- `test_report_render_parity.py`: KEEP 2: neither file loses a word of an over-tall cell; 1 of 4 tests kept
- `test_report_rich_text_fields.py`: KEEP 2: rich values never print as JSON and are never silently dropped; 2 of 14 tests kept
- `test_report_schedules_db.py`: KEEP 1: schedules send once, follow the owner's current scope and stop when unshared; 9 of 11 tests kept
- `test_report_schedules_unit.py`: KEEP 2: a schedule is due once per slot and never moves back; KEEP 3: weekday, hour and timezone are validated; KEEP 1: unsubscribe tokens are unguessable; KEEP 1: the runner stays off without mail or its switch; 8 of 25 tests kept
- `test_report_settings.py`: KEEP 1: photographs off is an absolute veto; KEEP 2: shaping never mutates the shared template; KEEP 3: two formats at once are refused; 3 of 33 tests kept
- `test_report_share_views_paging.py`: KEEP 5: every view of a share link is reachable; 1 of 1 tests kept
- `test_report_sketch_prototype_mapping.py`: KEEP 2: no field of a sketch or prototype is left out of every section; 1 of 10 tests kept
- `test_report_thumbnails.py`: KEEP 1: SVGs are never rendered, caps hold and a busy slot never fails the report; 3 of 5 tests kept
- `test_report_tool_owners.py`: KEEP 2: a tool's files belong to its head and every linked artisan in the export; 1 of 3 tests kept
- `test_report_worker.py`: KEEP 1: reports are built by the worker for their owner only, rechecked and bounded; KEEP 2: failures are reported and free the lane; 9 of 14 tests kept
- `test_report_xlsx.py`: KEEP 2: the workbook is valid, safe, complete, withholds refused words and keeps secrets out; 8 of 24 tests kept

## Annual plan, sanction orders, ministry dashboard and exports

29 files and 453 tests before; 25 files and 153 tests after.

### Deleted files

- `test_annual_plan_cold_start.py`: source-text checks of web controls, copy and colours (18 tests)
- `test_annual_plan_web_surface.py`: source-text checks of the web route and nav (6 tests)
- `test_sanction_awaiting_count_batched.py`: read batching, performance (3 tests)
- `test_sanction_order_undeletable.py`: refusal wording (6 tests)

### Deleted tests

`test_annual_plan_gate.py`

- `test_a_regional_director_is_refused_and_that_is_the_decision`: restatements of test 2
- `test_the_gate_is_a_rank_floor_and_not_the_admin_set`: restatements of test 2
- `test_the_refusal_is_one_sentence_that_names_the_tier`: refusal wording
- `test_the_refusal_sentence_is_imported_and_not_retyped_at_the_door`: refusal wording
- `test_the_dependency_is_async_like_every_other_require_in_this_product`: wiring checks
- `test_the_gate_lives_in_the_service_and_the_route_only_raises_it`: wiring checks

`test_annual_plan_is_not_a_workshop.py`

- `test_the_only_join_between_the_two_tables_is_the_promotion`: source sweeps of module names
- `test_no_module_outside_this_feature_even_names_the_plan_table`: source sweeps of module names
- `test_no_workshop_reading_service_knows_this_table_exists`: source sweeps of module names
- `test_the_plan_table_is_not_in_the_workshop_entity_registry`: source sweeps of module names
- `test_a_planned_row_id_is_not_a_workshop_id`: source sweeps of module names

`test_annual_plan_promotion.py`

- `test_every_promoted_key_promote_entry_seeds_is_a_real_workshop_setup_field`: registry meta checks
- `test_every_promoted_key_is_a_column_the_registry_actually_promotes`: registry meta checks
- `test_no_parser_clip_cap_exceeds_the_field_it_is_promoted_into`: registry meta checks
- `test_every_seeded_role_that_is_promoted_has_a_cap_mirror`: registry meta checks
- `test_every_column_promote_entry_passes_is_a_header_column_and_none_is_stage_one_owned`: registry meta checks
- `test_the_promotion_folds_the_lead_designer_into_the_set_that_is_checked_and_granted`: source-text checks
- `test_the_promotion_stamp_is_a_compare_and_set_and_not_a_blind_update`: source-text checks
- `test_a_plan_row_with_no_title_still_produces_a_scannable_workshop_title`: title and first-save details
- `test_the_promoted_workshop_survives_its_first_stage_one_save`: title and first-save details

`test_annual_plan_regional_scope.py`

- `test_states_are_stored_under_the_spelling_the_plan_rows_use`: spelling detail
- `test_a_manager_sees_every_state_and_no_scope`: allowed paths
- `test_a_regional_director_corrects_their_own_states_remarks`: allowed paths
- `test_a_manager_corrects_any_states_remarks`: allowed paths
- `test_a_manager_lists_every_regional_director_with_their_states`: allowed paths
- `test_a_manager_assigns_and_clears_states`: allowed paths
- `test_the_predicates`: predicate restatement

`test_annual_plan_routes.py`

- `test_the_literal_paths_are_declared_above_the_id_route`: route order
- `test_no_literal_path_is_declared_below_the_id_family`: route order
- `test_the_upload_takes_its_scalars_as_form_fields_and_not_query_parameters`: source-text wiring checks
- `test_the_upload_parses_off_the_event_loop`: source-text wiring checks
- `test_the_plan_year_form_field_refuses_a_non_year_with_a_422`: source-text wiring checks
- `test_the_service_writes_through_the_transaction_client_and_not_the_singleton`: source-text wiring checks
- `test_the_per_row_update_goes_through_one_named_seam`: source-text wiring checks
- `test_the_withdraw_flag_defaults_to_false_for_every_unrecognised_value`: flag parsing variants
- `test_the_withdraw_flag_is_true_only_for_an_explicit_yes`: flag parsing variants
- `test_the_sort_map_is_closed`: filter and sort internals
- `test_every_listing_order_carries_a_tiebreak`: filter and sort internals
- `test_the_list_filter_and_the_export_filter_are_the_same_function`: filter and sort internals
- `test_the_filter_note_is_built_from_exactly_the_arguments_the_filter_narrows_on`: filter and sort internals
- `test_an_unfiltered_export_declares_no_filter_at_all`: filter and sort internals
- `test_a_filtered_export_says_which_filter_it_was_taken_under`: filter and sort internals
- `test_the_standing_filter_is_derived_from_the_two_columns_that_carry_it`: filter and sort internals
- `test_an_unknown_standing_filters_nothing_rather_than_everything`: filter and sort internals
- `test_the_page_size_declares_the_bound_that_is_actually_enforced`: filter and sort internals
- `test_the_promote_arm_does_not_reach_for_the_workshop_create_gate`: filter and sort internals

`test_annual_plan_upload.py`

- `test_a_re_sorted_sheet_that_changes_nothing_writes_nothing`: no-op variants
- `test_a_re_spelled_workshop_number_updates_the_row_it_already_wrote`: no-op variants
- `test_a_change_is_reported_field_by_field_with_before_and_after`: report contents
- `test_the_report_names_every_count_the_screen_draws`: report contents
- `test_the_counts_add_up_to_the_rows_read`: report contents
- `test_the_change_list_says_when_it_was_truncated`: report contents
- `test_the_whole_year_export_is_still_allowed_to_withdraw`: allowed path
- `test_a_date_typed_as_text_is_stored_as_the_day_it_reads`: date parsing detail

`test_annual_plan_xlsx.py`

- `test_the_pro_forma_opens_without_excel_offering_to_repair_it`: template details
- `test_the_pro_forma_carries_no_example_rows`: template details
- `test_the_instructions_sheet_is_not_even_a_candidate_for_the_data_sheet`: template details
- `test_an_unfiltered_export_declares_no_filter_and_is_unchanged_by_the_marker`: filter marker details
- `test_a_filtered_export_declares_its_filter_and_reads_it_back`: filter marker details
- `test_a_declared_filter_is_bounded_before_it_reaches_a_refusal_message`: filter marker details
- `test_a_sheet_that_declares_no_filter_is_not_assumed_to_be_partial`: filter marker details
- `test_a_generated_workbooks_dates_round_trip_without_an_ambiguity_warning`: parsing variants
- `test_a_serial_number_column_is_never_mistaken_for_a_workshop_number`: parsing variants
- `test_the_same_reference_typed_three_ways_folds_to_one_key`: parsing variants
- `test_punctuation_is_not_folded_out_of_a_workshop_number`: parsing variants
- `test_a_row_with_no_workshop_number_is_reported_and_is_the_only_row_skipped`: parsing variants
- `test_a_real_excel_date_is_taken_exactly_as_excel_resolved_it`: parsing variants
- `test_a_text_date_is_read_day_first_and_the_ambiguity_is_reported`: parsing variants
- `test_an_unambiguous_text_date_is_read_without_a_warning`: parsing variants
- `test_an_unreadable_date_keeps_the_row_and_reports_the_cell`: parsing variants
- `test_an_end_date_before_the_start_date_keeps_both_and_says_so`: parsing variants
- `test_an_unrecognised_column_is_reported_by_name`: column and vocabulary matching
- `test_blank_padding_columns_are_not_reported_as_unrecognised`: column and vocabulary matching
- `test_renamed_reordered_and_pushed_down_columns_still_parse`: column and vocabulary matching
- `test_a_blank_spacer_row_is_skipped_in_silence`: column and vocabulary matching
- `test_an_unknown_workshop_kind_is_left_null_and_reported`: column and vocabulary matching
- `test_a_workshop_kind_is_matched_on_its_label_or_its_token`: column and vocabulary matching
- `test_a_state_spelling_the_list_does_not_know_is_kept_and_reported`: column and vocabulary matching
- `test_a_known_state_spelling_is_resolved_to_its_canonical_name`: column and vocabulary matching
- `test_a_bad_district_is_not_reported_twice_when_the_state_was_the_mistake`: column and vocabulary matching
- `test_every_way_a_person_writes_a_financial_year_reads_as_one_int`: year parsing and naming details
- `test_a_plan_year_typed_as_a_number_or_stored_as_a_date_still_reads`: year parsing and naming details
- `test_the_filename_is_the_last_fallback_for_the_year_and_the_details_sheet_outranks_it`: year parsing and naming details
- `test_the_year_label_is_rendered_and_never_stored`: year parsing and naming details
- `test_the_export_filename_is_pure_ascii`: year parsing and naming details
- `test_an_empty_upload_is_refused_with_the_pro_forma_named`: year parsing and naming details
- `test_a_formula_with_no_cached_result_is_reported_as_a_formula`: year parsing and naming details

`test_importers_off_the_loop.py`

- `test_every_importer_parses_its_workbook_off_the_event_loop`: same fix, covered by the proofs

`test_ministry_dashboard_attention_export.py`

- `test_every_attention_word_but_setup_is_a_query`: query and summary details
- `test_the_identity_columns_include_both_numbers_on_the_roster`: query and summary details
- `test_the_workbook_built_in_batches_matches_the_one_built_at_once`: query and summary details
- `test_the_job_list_never_reads_the_stored_file_and_the_build_is_off_the_loop`: query and summary details
- `test_a_raw_job_row_reads_like_a_model_row`: query and summary details
- `test_the_export_routes_are_their_own_module_and_the_register_stays_read_only`: query and summary details
- `test_the_summary_carries_the_cards_the_states_and_the_rupees`: query and summary details
- `test_each_card_opens_the_list_it_counted`: query and summary details

`test_ministry_dashboard_gate.py`

- `test_the_set_has_a_hole_no_rank_floor_can_express`: gate restatements and source-text mirrors
- `test_the_web_mirrors_the_server_gate`: gate restatements and source-text mirrors
- `test_the_gate_is_not_the_desk_cards_audience`: gate restatements and source-text mirrors
- `test_the_refusal_sentence_is_identical_on_both_surfaces`: gate restatements and source-text mirrors
- `test_the_route_guard_row_is_not_nested_under_a_narrower_prefix`: gate restatements and source-text mirrors
- `test_the_prefix_declares_no_parameterised_path`: gate restatements and source-text mirrors
- `test_the_narrowed_scope_is_the_oversight_relation_and_not_a_new_one`: gate restatements and source-text mirrors
- `test_the_scope_sentence_never_claims_the_estate_to_an_officer`: gate restatements and source-text mirrors
- `test_the_page_prints_the_servers_sentence_and_composes_none_of_its_own`: gate restatements and source-text mirrors
- `test_the_standing_groups_partition_the_enum`: standing groups and roll-up arithmetic
- `test_a_draft_is_newly_registered_and_not_ongoing`: standing groups and roll-up arithmetic
- `test_an_unknown_status_is_in_no_group_rather_than_the_first_one`: standing groups and roll-up arithmetic
- `test_an_unrecognised_standing_is_ignored_rather_than_refused`: standing groups and roll-up arithmetic
- `test_an_unscored_workshop_carries_a_reason_and_never_a_zero`: standing groups and roll-up arithmetic
- `test_the_roll_up_is_the_clients_arithmetic_to_the_rounding`: standing groups and roll-up arithmetic
- `test_the_register_export_columns_are_pinned`: standing groups and roll-up arithmetic
- `test_the_page_says_what_the_download_does_and_does_not_hold`: standing groups and roll-up arithmetic
- `test_the_three_people_registers_are_declared_on_this_prefix`: standing groups and roll-up arithmetic
- `test_the_people_scope_sentence_never_claims_the_estate_to_an_officer`: register disclosure details
- `test_the_scope_sentence_changes_when_an_account_directory_is_folded_in`: register disclosure details
- `test_every_people_list_carries_its_own_scope_and_scope_label`: register disclosure details
- `test_a_people_row_is_four_identity_keys_and_measurements_and_nothing_about_the_roster`: register disclosure details
- `test_the_designer_register_adds_only_the_two_link_counts_it_documents`: register disclosure details
- `test_a_creator_is_counted_as_a_designer_only_where_they_wrote_the_workshop`: register disclosure details
- `test_the_unposted_folds_list_the_tiers_whose_job_the_post_is_and_no_administrator`: register disclosure details
- `test_the_designer_register_says_how_much_of_the_roster_it_cannot_show`: register disclosure details
- `test_the_roster_gap_derives_its_role_set_and_names_no_role`: register disclosure details
- `test_the_roster_gap_counts_exactly_the_roles_the_fold_does_not_list`: register disclosure details
- `test_the_roster_gap_discloses_counts_and_never_an_address`: register disclosure details
- `test_a_failed_gap_measurement_never_reads_as_nothing_missing`: register disclosure details
- `test_the_gap_sentence_is_absent_when_nothing_is_missing`: register disclosure details
- `test_a_cut_roster_read_says_the_gap_is_a_floor`: register disclosure details
- `test_the_officer_register_adds_only_the_capacity_breakdown_it_documents`: register disclosure details
- `test_the_inspector_register_adds_only_the_two_feedback_counts_it_documents`: register disclosure details
- `test_a_person_with_no_workshop_says_so_rather_than_reporting_nought_per_cent`: ordering, shims and feedback counts
- `test_the_person_roll_up_is_the_registers_arithmetic_to_the_rounding`: ordering, shims and feedback counts
- `test_a_capped_scan_says_so_in_a_sentence_and_a_complete_one_says_nothing`: ordering, shims and feedback counts
- `test_the_people_scan_order_is_the_registers_order_tiebreak_included`: ordering, shims and feedback counts
- `test_the_people_order_is_total_so_a_paged_register_serves_nobody_twice`: ordering, shims and feedback counts
- `test_the_unposted_directories_are_offered_exactly_where_their_own_gate_already_admits`: ordering, shims and feedback counts
- `test_the_designer_roster_fold_reuses_a_door_every_tier_here_already_clears`: ordering, shims and feedback counts
- `test_a_directory_that_could_not_be_read_is_not_reported_as_an_empty_one`: ordering, shims and feedback counts
- `test_every_optional_people_read_has_its_own_shim_and_the_primary_reads_have_none`: ordering, shims and feedback counts
- `test_the_feedback_columns_are_none_when_the_aggregate_could_not_be_read`: ordering, shims and feedback counts
- `test_the_feedback_nobody_on_this_list_filed_is_counted_rather_than_dropped`: ordering, shims and feedback counts
- `test_the_group_by_count_shim_is_reused_rather_than_re_derived`: ordering, shims and feedback counts
- `test_the_people_reads_use_the_relations_and_not_the_promoted_string`: ordering, shims and feedback counts

`test_ministry_exports_mail.py`

- `test_nothing_goes_while_a_pack_of_the_month_is_unfinished`: scheduling variants
- `test_on_demand_packs_never_enqueue_mail`: scheduling variants

`test_ministry_exports_queue.py`

- `test_a_stale_build_goes_back_to_the_queue_with_a_backoff`: backoff variants
- `test_failed_after_max_attempts`: backoff variants
- `test_a_scheme_with_no_workshops_is_empty_and_has_no_files`: scheme selection details
- `test_unstated_selects_workshops_with_no_kind`: scheme selection details
- `test_the_cap_truncates_and_says_so`: scheme selection details

`test_ministry_exports_routes.py`

- `test_the_whole_estate_tiers_are_let_in`: allowed paths
- `test_recipients_can_be_added_changed_and_removed`: allowed paths
- `test_the_account_search_offers_only_eligible_accounts`: allowed paths
- `test_a_storage_hiccup_is_not_reported_as_removed`: storage error variant

`test_ministry_exports_schedule.py`

- `test_nothing_is_owed_before_the_run_hour_on_the_first`: calendar arithmetic
- `test_january_owes_the_december_before`: calendar arithmetic
- `test_a_worker_down_on_the_first_catches_up_on_the_third`: calendar arithmetic
- `test_india_time_decides_the_day_not_utc`: calendar arithmetic
- `test_the_digest_window_is_the_first_week_from_the_run_hour`: calendar arithmetic
- `test_two_passes_queue_exactly_seven_packs_for_the_month_before`: calendar arithmetic
- `test_a_month_to_date_pack_is_rebuilt_once_the_month_is_over`: calendar arithmetic
- `test_the_switch_off_does_nothing`: switch-off path

`test_sanction_import.py`

- `test_one_name_one_address_and_nobody_on_file_is_recorded_without_a_question`: name and address matching variants
- `test_case_and_whitespace_differences_are_folded_and_never_asked_about`: name and address matching variants
- `test_a_team_keeps_the_order_it_was_typed_in_and_the_lead_is_first`: name and address matching variants
- `test_two_names_and_three_addresses_goes_to_the_human_with_the_surplus_named`: name and address matching variants
- `test_no_addresses_at_all_always_asks_and_pre_fills_from_a_unique_roster_match`: name and address matching variants
- `test_no_addresses_and_no_roster_match_asks_with_nothing_to_offer`: name and address matching variants
- `test_no_names_but_a_known_address_takes_the_name_on_file_and_says_so`: name and address matching variants
- `test_no_names_and_an_address_nobody_knows_has_to_ask`: name and address matching variants
- `test_a_name_that_merely_differs_from_the_record_is_imported_with_a_warning`: name and address matching variants
- `test_a_name_and_an_address_naming_two_known_people_goes_to_the_human`: name and address matching variants
- `test_a_common_name_alone_does_not_manufacture_a_question`: name and address matching variants
- `test_an_account_with_no_empanelment_is_ordinary_and_not_a_refusal`: name and address matching variants
- `test_the_same_address_twice_in_one_cell_collapses_and_takes_its_name_with_it`: name and address matching variants
- `test_two_spellings_of_one_gmail_collapse_and_the_warning_names_both`: name and address matching variants
- `test_the_same_designer_on_two_rows_is_not_a_failure_at_all`: name and address matching variants
- `test_a_standing_refusal_beats_a_question_on_the_same_row`: report and body shape details
- `test_rows_the_parser_dropped_are_still_counted_as_read`: report and body shape details
- `test_the_three_lists_always_travel_even_when_empty`: report and body shape details
- `test_the_lead_is_element_zero_and_the_rest_become_co_designers`: report and body shape details
- `test_the_import_body_is_the_officers_own_form_plus_two_provenance_columns`: report and body shape details
- `test_an_import_hands_back_first_sign_in_links_as_the_form_does`: report and body shape details

`test_sanction_officer_cannot_author_own_workshop.py`

- `test_load_workshop_or_404_calls_the_guard`: allowed paths and wiring
- `test_the_guard_runs_before_the_deleted_check_reports_a_conflict`: allowed paths and wiring
- `test_the_officer_may_still_read_the_workshop_they_sanctioned`: allowed paths and wiring
- `test_the_refusal_names_the_reason_rather_than_hiding_the_workshop`: allowed paths and wiring
- `test_a_workshop_somebody_else_created_is_untouched`: allowed paths and wiring
- `test_an_order_recorded_by_a_different_officer_is_untouched`: allowed paths and wiring
- `test_a_workshop_with_no_sanction_order_is_untouched`: allowed paths and wiring
- `test_the_lookup_is_keyed_on_the_workshop_and_not_on_the_officer`: allowed paths and wiring
- `test_a_designer_who_created_their_own_workshop_pays_nothing`: allowed paths and wiring

`test_sanction_order_designer_eligibility.py`

- `test_the_refusal_is_exactly_the_roles_the_rank_test_and_the_set_disagree_about`: refusal set and wording variants
- `test_an_account_the_flow_will_lift_is_never_refused`: refusal set and wording variants
- `test_an_account_that_can_already_run_workshops_is_never_refused`: refusal set and wording variants
- `test_no_existing_account_is_never_refused`: refusal set and wording variants
- `test_the_refusal_names_the_role_the_account_actually_holds`: refusal set and wording variants
- `test_an_officer_naming_somebody_else_is_not_refused`: refusal set and wording variants
- `test_an_officer_with_no_readable_address_refuses_nobody`: refusal set and wording variants
- `test_the_refusal_tells_the_officer_who_can_record_it_instead`: refusal set and wording variants
- `test_a_new_address_is_admitted_with_all_four_fields`: field fill details
- `test_an_administrators_row_keeps_its_tier_its_name_and_who_decided_it`: field fill details
- `test_a_tier_below_designer_is_lifted_rather_than_preserved`: field fill details
- `test_a_row_with_nothing_on_it_is_filled_in_rather_than_left_empty`: field fill details
- `test_a_row_already_carrying_this_orders_note_is_not_annotated_twice`: field fill details
- `test_the_helper_decides_every_field_admit_would_otherwise_overwrite`: field fill details
- `test_every_phase_zero_refusal_is_asked_above_the_transaction`: field fill details
- `test_the_sibling_eligibility_rule_is_not_called_here`: field fill details

`test_sanction_order_gate.py`

- `test_recording_a_sanction_is_strictly_wider_than_creating_a_workshop`: gate comparisons
- `test_the_create_workshop_gate_is_unchanged_by_this_feature`: gate comparisons
- `test_the_awaiting_count_is_declared_before_the_id_route`: route order, wording and web mirrors
- `test_the_refusal_sentence_is_identical_on_every_surface`: route order, wording and web mirrors
- `test_the_web_and_the_server_agree_on_the_threshold`: route order, wording and web mirrors
- `test_the_route_guard_row_is_not_nested_under_admin`: route order, wording and web mirrors
- `test_the_sanction_key_normalisation_matches_the_empanelment_one`: registry and normalisation details
- `test_the_stored_number_keeps_the_ministrys_own_spelling`: registry and normalisation details
- `test_the_registry_never_grows_a_second_sanction_amount`: registry and normalisation details
- `test_the_sanction_facts_are_not_promoted_columns`: registry and normalisation details
- `test_the_designer_directory_is_the_fifth_door_and_not_a_widened_gate`: directory and route shape details
- `test_the_designer_directory_answers_four_keys_and_no_roster_judgement`: directory and route shape details
- `test_the_upload_pair_is_a_preview_then_a_write_and_never_one_route`: directory and route shape details

`test_sanction_orders.py`

- `test_a_new_account_is_offered_a_seventy_two_hour_invite_link`: sign-in variants
- `test_a_designer_who_signs_in_with_google_first_is_not_held_and_the_link_still_works`: sign-in variants
- `test_a_gmail_alias_lands_on_one_mailbox_and_can_still_sign_in`: sign-in variants
- `test_the_stage_one_copy_is_seeded_and_is_a_copy`: stage seeding and count details
- `test_the_missing_list_is_the_registrys_and_not_a_second_count`: stage seeding and count details
- `test_a_sanctioned_workshop_carries_its_order_and_an_ad_hoc_one_does_not`: stage seeding and count details
- `test_the_sanction_order_admits_nobody_to_the_pending_queue`: stage seeding and count details
- `test_a_throttled_link_does_not_roll_back_the_sanction_order`: stage seeding and count details
- `test_the_awaiting_count_matches_the_rows_the_list_calls_unready`: stage seeding and count details

`test_sanction_orders_xlsx.py`

- `test_every_pro_forma_heading_is_one_this_reader_finds`: template details
- `test_the_pro_forma_has_no_row_anybody_could_upload`: template details
- `test_the_instructions_sheet_is_not_even_a_candidate_for_the_data_sheet`: template details
- `test_no_clip_cap_exceeds_the_field_it_is_written_into`: template details
- `test_the_in_file_fold_is_the_registers_own_fold`: template details
- `test_the_amount_survives_every_spelling_an_office_uses`: parsing variants and wording
- `test_more_than_two_decimal_places_is_rounded_and_said_rather_than_refused`: parsing variants and wording
- `test_a_comma_is_the_only_separator`: parsing variants and wording
- `test_a_line_break_or_a_semicolon_is_reported_and_never_split_on`: parsing variants and wording
- `test_an_empty_segment_is_dropped_and_counted_before_anything_compares_the_counts`: parsing variants and wording
- `test_whitespace_of_every_invisible_kind_is_folded_silently`: parsing variants and wording
- `test_a_cell_with_a_whole_column_pasted_into_it_is_cut_and_said`: parsing variants and wording
- `test_the_two_columns_keep_their_positions_through_the_reader`: parsing variants and wording
- `test_fold_name_is_for_comparison_and_never_for_storage`: parsing variants and wording
- `test_a_row_with_no_order_number_is_reported_and_not_dropped_in_silence`: parsing variants and wording
- `test_two_rows_with_one_number_name_each_other`: parsing variants and wording
- `test_a_blank_spacer_row_is_the_one_silent_skip`: parsing variants and wording
- `test_a_row_whose_date_or_amount_is_unreadable_is_still_returned`: parsing variants and wording
- `test_an_unrecognised_heading_is_named_and_the_padding_is_not`: parsing variants and wording
- `test_an_empty_upload_is_refused_with_a_sentence_and_not_a_stack_trace`: parsing variants and wording
- `test_a_text_date_is_read_day_first_and_says_so_when_both_readings_are_possible`: parsing variants and wording
- `test_the_date_rule_is_imported_rather_than_copied`: parsing variants and wording
- `test_this_module_never_imports_the_sanction_service`: parsing variants and wording

`test_sanction_planned_workshop.py`

- `test_the_sanction_module_reaches_the_plan_only_through_its_own_service`: wiring checks
- `test_stage_one_declares_the_sanctioned_amount_on_the_cover`: wiring checks
- `test_promotion_and_the_sanction_door_share_one_fill_rule`: wiring checks
- `test_the_lookup_matches_only_the_exact_number`: lookup and display details
- `test_an_opened_row_is_listed_but_cannot_be_picked`: lookup and display details
- `test_stage_one_is_filled_from_the_plan_and_carries_the_amount`: lookup and display details
- `test_the_create_response_says_stage_one_was_filled`: lookup and display details
- `test_an_order_without_a_pick_is_unchanged`: lookup and display details
- `test_the_plan_shows_the_sanction_that_opened_its_row`: lookup and display details

`test_sanction_reissue_codesigner.py`

- `test_the_order_names_a_team_whose_accounts_it_created`: allowed paths and bookkeeping
- `test_every_sanction_recorder_may_reissue_a_co_designers_link`: allowed paths and bookkeeping
- `test_each_link_records_the_officer_who_issued_it`: allowed paths and bookkeeping
- `test_leaving_the_designer_out_still_reissues_the_lead`: allowed paths and bookkeeping
- `test_somebody_the_order_does_not_name_is_a_404`: allowed paths and bookkeeping

### Parametrize lists cut down

- `test_sanction_order_gate.py::test_every_house_style_of_one_number_normalises_to_one_key`: 5 to 3 cases

### Kept

- `test_annual_plan_gate.py`: KEEP 1: only the ministry administrator and above manage the plan; 3 of 9 tests kept
- `test_annual_plan_is_not_a_workshop.py`: KEEP 2: planned rows never count, stream or report as workshops; 4 of 9 tests kept
- `test_annual_plan_promotion.py`: KEEP 3: the promote body is bounded like the create body; KEEP 2: a row promotes once, never when withdrawn, and never orphans a workshop; KEEP 1: ineligible designers refuse the promotion; a named lead is granted; 11 of 20 tests kept
- `test_annual_plan_regional_scope.py`: KEEP 1: regional directors see and edit only their own states; other tiers are refused; KEEP 1: national acts and scope assignment stay the managers'; KEEP 2: the last permitted write is what the rows hold; 8 of 15 tests kept
- `test_annual_plan_routes.py`: KEEP 1: every plan route carries the gate and every reader narrows to the caller's scope; KEEP 2: a filtered sheet cannot withdraw the rows its filter hid; KEEP 2: the upload never writes to the design workshop table; 4 of 23 tests kept
- `test_annual_plan_upload.py`: KEEP 2: uploads create, update and withdraw only what they should and are idempotent; KEEP 2: wrong years are refused and a failure writes nothing; KEEP 1: the row ceiling, non-workbooks and designers are refused; 13 of 21 tests kept
- `test_annual_plan_xlsx.py`: KEEP 2: the workbook round-trips, duplicates import once, the ceiling holds, non-workbooks are refused; KEEP 2: no stored value exceeds its column; KEEP 3: out-of-range or inconsistent plan years are refused; 7 of 40 tests kept
- `test_importers_off_the_loop.py`: KEEP 6: failing-first proofs kept in failing_first.json; 3 of 4 tests kept
- `test_ministry_dashboard_attention_export.py`: KEEP 1: the export masks identities, refuses designers and other readers; 4 of 12 tests kept
- `test_ministry_dashboard_gate.py`: KEEP 1: the dashboard audience, its gate on every route and its estate scope; KEEP 1: exports read no stage content and mask by construction; KEEP 1: people registers compose scope safely and name no privileged account; KEEP 3: the people envelope keys, parsed by the web unit spec; 11 of 58 tests kept
- `test_ministry_export_formula_cells.py`: KEEP 1: designer text starting with an equals sign is stored as text; 1 of 1 tests kept
- `test_ministry_exports_mail.py`: KEEP 1: one digest per recipient, never to demoted or suspended recipients, never a storage link; 4 of 6 tests kept
- `test_ministry_exports_queue.py`: KEEP 2: one claimer per row, failed builds end and never leave a ready row without files; 4 of 9 tests kept
- `test_ministry_exports_routes.py`: KEEP 1: routes are off by default, refuse everyone else and refuse bad inputs; KEEP 1: links are refused before ready, gone when removed, short-lived and logged; 7 of 11 tests kept
- `test_ministry_exports_schedule.py`: KEEP 2: pack keys stay out of media and backups and reruns write nothing twice; 3 of 11 tests kept
- `test_sanction_import.py`: KEEP 2: bad rows are refused, never offered for confirmation; KEEP 2: the preview writes nothing, refusals cost nothing, skips are counted; KEEP 2: the ledger records the upload; 10 of 31 tests kept
- `test_sanction_link_email_db.py`: KEEP 5: sanction links and reminders go by email; 1 of 1 tests kept
- `test_sanction_officer_cannot_author_own_workshop.py`: KEEP 1: an officer who records an order cannot write that workshop; 2 of 11 tests kept
- `test_sanction_order_designer_eligibility.py`: KEEP 1: eligibility follows the real access predicate and officers cannot name themselves; KEEP 2: tiers above designer are never lowered and a second order appends; KEEP 1: no link is reissued on the master admin's mailbox; 6 of 22 tests kept
- `test_sanction_order_gate.py`: KEEP 1: the sanction gate floor, on every route, and content-admin-only deletes; KEEP 2: every spelling of one number is one key; KEEP 1: the designer directory offers no admin account to an officer; KEEP 2: standing refusals are never offered for confirmation; 7 of 20 tests kept
- `test_sanction_orders.py`: KEEP 2: orders create their rows once, reuse accounts, never demote, refuse duplicates and bars, leave no orphans; KEEP 2: amounts are exact and positive at the door and in the table; KEEP 1: reissue, revoke, officer and mailbox rules; 21 of 30 tests kept
- `test_sanction_orders_xlsx.py`: KEEP 2: the pro forma round-trips and amounts are exact, never guessed or negative; KEEP 2: oversized and empty sheets are refused or cut; 8 of 31 tests kept
- `test_sanction_planned_workshop.py`: KEEP 2: an order opens one planned workshop, within the officer's states, never a withdrawn row; KEEP 2: a seed that wrote nothing is reported as failed; 5 of 14 tests kept
- `test_sanction_reissue_codesigner.py`: KEEP 1: who may reissue co-designer links and to whom; 5 of 10 tests kept
- `test_sanction_reissue_established_account.py`: KEEP 1: an established account gets no password link from the register; 1 of 1 tests kept

## Badges, designer roster, inspectors, oversight, census, usage and digests

20 files and 446 tests before; 20 files and 166 tests after.

### Deleted tests

`test_badges.py`

- `test_an_entitled_caller_gets_every_member`: allowed path
- `test_the_answer_is_held_for_the_ttl_and_fresh_bypasses_and_refreshes_it`: cache lifetime and invalidation details
- `test_marking_notices_read_drops_only_the_callers_held_answer`: cache lifetime and invalidation details
- `test_saving_preferences_drops_the_callers_held_answer`: cache lifetime and invalidation details

`test_completion_matrix_scope.py`

- `test_the_unscoped_matrix_does_not_load_answers_or_media`: query loading details
- `test_the_scoped_matrix_is_deliberately_left_alone`: query loading details
- `test_a_photograph_tagged_with_its_question_still_completes_that_section`: media completion variants
- `test_a_clip_whose_filename_leads_with_the_section_code_still_counts`: media completion variants
- `test_an_artisan_that_does_not_exist_is_still_not_found`: 404 detail

`test_designer_empanelment_auto.py`

- `test_a_lost_race_is_answered_quietly_instead_of_breaking_the_sign_in`: race variants of test 5
- `test_the_losing_half_of_a_race_for_a_new_designer_is_let_in_on_the_winners_row`: race variants of test 5
- `test_approving_a_waiting_request_at_designer_empanels_them`: approval variants
- `test_correcting_a_rows_role_up_to_designer_empanels_them`: approval variants
- `test_an_approvals_empanelment_waits_for_the_person_to_actually_arrive`: approval variants
- `test_a_designer_admitted_with_gmail_dots_signs_in_without_them`: Gmail spelling variants covered by test_designer_roster
- `test_dots_outside_gmail_are_two_different_people`: Gmail spelling variants covered by test_designer_roster
- `test_a_dotted_gmail_row_is_the_row_the_undotted_sign_in_lands_on`: Gmail spelling variants covered by test_designer_roster
- `test_the_mirror_finds_an_empanelment_stored_under_a_gmail_alias`: mirror variants
- `test_mirroring_the_same_revocation_twice_moves_nothing`: mirror variants
- `test_re_deciding_a_barred_row_does_not_re_end_an_empanelment_an_admin_restored`: mirror variants
- `test_ending_an_empanelment_leaves_an_admin_alone_when_the_account_is_a_gmail_alias`: mirror variants
- `test_a_person_with_no_row_on_the_other_roster_is_a_silent_no_op`: mirror variants

`test_designer_prefill_contract.py`

- `test_every_prefilled_profile_column_has_a_receiving_field`: registry mapping meta checks
- `test_every_prefilled_profile_column_is_a_real_profile_column`: registry mapping meta checks
- `test_every_writable_profile_column_is_either_prefilled_or_named_here`: registry mapping meta checks
- `test_the_exemption_list_cannot_name_a_column_that_is_also_carried`: registry mapping meta checks
- `test_the_designer_boxes_stage_3_gained_are_all_there`: registry mapping meta checks
- `test_a_datetime_column_reaches_a_date_field_as_a_plain_yyyy_mm_dd`: registry mapping meta checks
- `test_every_prefilled_value_survives_the_coercion_that_seeds_it`: registry mapping meta checks
- `test_a_validated_ceiling_is_the_one_the_API_actually_applies`: registry mapping meta checks
- `test_the_recorded_prefill_gaps_are_all_still_real`: registry mapping meta checks
- `test_each_prefilled_key_is_answered_by_exactly_one_singleton_entity`: registry mapping meta checks

`test_designer_prefill_workshop.py`

- `test_every_mapped_column_has_an_answer_here`: column mapping details
- `test_each_profile_column_reaches_its_stage_field`: column mapping details
- `test_the_lookup_includes_the_location`: column mapping details
- `test_the_location_answers_a_blank_address_column`: column mapping details
- `test_the_place_name_answers_the_city_when_there_is_no_district`: column mapping details
- `test_a_typed_column_wins_over_the_location`: column mapping details
- `test_a_source_with_no_profile_answers_nothing`: route answer details
- `test_the_route_answers_the_designer_and_the_non_empty_values`: route answer details

`test_designer_profile_location.py`

- `test_the_saved_address_is_readable_again_on_the_next_read`: location helper details
- `test_the_provenance_group_holds_only_what_the_body_carried`: location helper details
- `test_the_flat_columns_still_read_on_a_profile_that_has_no_location`: location helper details
- `test_the_two_addresses_are_returned_side_by_side_and_unmerged`: location helper details
- `test_the_profile_body_takes_an_address_and_never_a_row_id`: location helper details
- `test_the_route_attaches_the_location_with_the_shared_helper`: location helper details
- `test_the_months_round_trip_beside_the_years`: month variants
- `test_zero_months_and_no_answer_stay_different_on_the_wire`: month variants
- `test_both_record_types_refuse_the_same_out_of_band_month`: month variants
- `test_eleven_months_is_accepted_on_both`: month variants
- `test_an_artisan_create_may_leave_the_months_unanswered`: month variants
- `test_an_address_written_before_rich_text_is_stored_and_prefilled_unchanged`: rich text address details
- `test_a_formatted_address_is_stored_verbatim_and_reaches_the_report_as_words`: rich text address details
- `test_a_multi_paragraph_address_reaches_the_report_cover_as_one_line`: rich text address details
- `test_the_address_ceiling_counts_the_designers_words_and_not_the_json_around_them`: rich text address details

`test_designer_roster.py`

- `test_a_wrong_password_is_still_a_401_on_an_empanelled_account`: allowed paths
- `test_an_admin_with_no_roster_row_is_never_gated`: allowed paths
- `test_an_admin_with_a_suspended_roster_row_still_signs_in`: allowed paths
- `test_a_volunteer_is_not_gated_by_the_designer_roster`: allowed paths
- `test_first_seen_is_stamped_on_a_successful_sign_in_and_not_on_a_refused_one`: first-seen and creation details
- `test_the_first_seen_stamp_records_the_first_sign_in_not_the_latest`: first-seen and creation details
- `test_a_rostered_email_with_no_account_is_created_as_a_designer`: first-seen and creation details
- `test_the_directory_hides_a_suspended_designer_unless_asked`: directory listing details
- `test_the_directory_cap_is_spent_on_designers_the_roster_still_admits`: directory listing details
- `test_the_directory_leaves_out_a_professor_the_viewer_write_would_refuse`: directory listing details
- `test_an_empty_save_is_not_a_creation_and_is_not_refused`: prefill and profile variants
- `test_a_profile_that_already_has_content_may_save_without_an_empanelment_number`: prefill and profile variants
- `test_the_profile_belongs_to_the_people_who_run_workshops`: prefill and profile variants
- `test_a_new_workshop_starts_with_the_creators_profile_in_stages_1_and_3`: prefill and profile variants
- `test_a_workshop_that_names_no_designer_still_carries_the_ADMINS_details`: prefill and profile variants
- `test_a_named_designer_with_no_profile_leaves_the_boxes_EMPTY_on_a_real_database`: prefill and profile variants
- `test_naming_one_designer_and_granting_a_team_seeds_only_the_NAMED_designers_details`: prefill and profile variants
- `test_the_prefilled_designer_name_reaches_the_promoted_column`: prefill and profile variants
- `test_a_creator_with_no_profile_gets_an_empty_stage_one`: prefill and profile variants
- `test_nothing_canonicalises_to_nothing`: canonicalisation helpers
- `test_the_match_keys_are_the_literal_first_and_the_mailbox_second`: canonicalisation helpers
- `test_a_row_written_before_canonicalisation_still_admits_its_own_spelling`: canonicalisation helpers
- `test_admitting_an_aliased_address_stores_the_mailbox_on_both_rosters`: canonicalisation helpers

`test_designer_roster_names.py`

- `test_an_empanelment_is_created_carrying_the_allow_lists_name`: name carrying details
- `test_no_name_on_the_allow_list_leaves_the_column_null_rather_than_empty`: name carrying details
- `test_an_empanelment_with_no_allow_list_row_at_all_is_still_created`: name carrying details
- `test_the_name_is_found_across_a_gmail_dot`: name carrying details
- `test_the_canonical_spelling_wins_when_both_rows_carry_a_name`: name carrying details
- `test_a_row_without_a_name_never_shadows_one_that_has_a_name`: name carrying details
- `test_a_canonical_address_cannot_reach_a_dotted_allow_list_row`: name carrying details
- `test_adopting_a_name_refuses_a_row_that_already_has_one`: name carrying details
- `test_adopting_a_name_fills_a_row_that_has_none`: name carrying details
- `test_a_whitespace_only_allow_list_name_is_not_carried`: name carrying details
- `test_adopting_a_blank_name_is_a_no_op_rather_than_a_write_of_null`: name carrying details
- `test_adopting_a_name_for_an_empanelment_that_does_not_exist_writes_nothing`: name carrying details
- `test_a_suspended_empanelment_takes_the_name_and_keeps_its_suspension`: name carrying details

`test_dw_inspector_scope.py`

- `test_the_inspection_list_honours_the_scope`: list filter variants
- `test_the_scope_survives_a_search`: list filter variants
- `test_the_workshops_creator_may_inspect_it_when_they_wrote_none_of_it`: allowed path
- `test_re_saving_an_unchanged_set_does_not_restamp_the_assignment`: bookkeeping and picker details
- `test_the_roster_names_the_person_it_assigns`: bookkeeping and picker details
- `test_the_picker_offers_inspectors_and_excludes_the_barred`: bookkeeping and picker details
- `test_the_literal_picker_path_is_not_swallowed_by_the_workshop_id_route`: bookkeeping and picker details
- `test_a_send_back_moves_the_status_writes_the_row_and_names_the_officer`: send-back status details
- `test_a_second_officer_sending_back_files_a_row_and_does_not_move_the_status`: send-back status details
- `test_a_designers_edit_is_the_resubmission_and_a_replay_is_not`: send-back status details
- `test_the_designers_own_read_carries_the_register_and_refuses_the_box`: send-back status details

`test_dw_inspector_scope_gate.py`

- `test_an_inspector_reaches_their_own_read_surface`: allowed paths
- `test_an_administrator_reaches_the_surface_and_the_rows_decide_what_they_see`: allowed paths
- `test_an_assigner_reaches_the_inspection_roster_and_the_picker`: allowed paths
- `test_the_literal_path_is_not_swallowed_by_the_workshop_id_route`: route shape checks
- `test_the_inspection_surface_offers_only_the_two_write_doors_it_is_allowed`: route shape checks
- `test_both_allowed_write_doors_actually_exist`: route shape checks
- `test_the_read_only_loader_has_no_for_edit_parameter`: route shape checks
- `test_a_stranger_holds_neither`: predicate restatements
- `test_a_viewer_row_does_not_satisfy_has_oversight_scope_either`: predicate restatements
- `test_the_two_clauses_are_different_expressions_over_different_relations`: predicate restatements
- `test_the_tier_stays_out_of_the_designer_set_and_the_holders_overlap_it_by_ruling`: predicate restatements
- `test_no_other_module_names_the_inspection_predicates`: source sweeps
- `test_a_classified_reader_speaks_the_table_and_none_of_the_predicates`: source sweeps
- `test_the_sweep_actually_reaches_the_modules_it_is_defending`: source sweeps

`test_oversight_create_craft_unit.py`

- `test_a_picked_craft_writes_its_id_and_the_lists_own_name`: craft resolution details covered by test_craft_catalogue_api
- `test_a_bare_name_is_matched_onto_the_list`: craft resolution details covered by test_craft_catalogue_api
- `test_a_name_the_list_does_not_hold_is_kept_as_typed_with_no_id`: craft resolution details covered by test_craft_catalogue_api
- `test_no_craft_writes_neither_column`: craft resolution details covered by test_craft_catalogue_api
- `test_the_door_calls_the_same_craft_resolver_as_the_ordinary_create`: craft resolution details covered by test_craft_catalogue_api

`test_oversight_roster_paging.py`

- `test_without_an_offset_the_first_page_keeps_its_old_shape`: first-page shape

`test_public_census.py`

- `test_every_record_type_is_counted_exactly_once`: count and date details
- `test_the_census_counts_every_row_held_not_only_the_approved_ones`: count and date details
- `test_the_census_is_mounted_at_the_public_path_the_cdn_rule_would_be_scoped_to`: count and date details
- `test_the_only_strings_in_the_census_are_the_two_as_of_stamps`: count and date details
- `test_the_printed_date_is_the_day_the_stamped_instant_actually_falls_on`: count and date details
- `test_the_eight_counts_go_out_together_not_one_cross_region_trip_at_a_time`: caching and batching
- `test_a_burst_of_twenty_requests_costs_one_round_of_counts_not_twenty`: caching and batching
- `test_bursts_on_two_different_event_loops_both_work`: caching and batching
- `test_a_second_request_inside_the_ttl_reads_nothing`: caching and batching
- `test_the_census_is_recounted_once_it_expires`: caching and batching
- `test_an_empty_corpus_is_distinguishable_from_a_database_that_would_not_answer`: caching and batching
- `test_an_unreachable_database_does_not_500_the_landing_page`: degradation variants
- `test_an_uncountable_census_carries_no_as_of_date`: degradation variants
- `test_a_failure_after_a_good_count_serves_the_last_figures_and_admits_they_are_stale`: degradation variants
- `test_a_failed_count_is_not_retried_by_every_arriving_request`: degradation variants
- `test_no_cache_is_told_to_hold_a_copy_longer_than_this_process_considers_one_current`: degradation variants
- `test_a_degraded_answer_earns_a_shorter_cache_life_never_a_longer_one`: degradation variants

`test_usage_metrics.py`

- `test_a_bucket_with_no_identified_people_at_all_is_reported_in_full`: timeline and latency details
- `test_an_hourly_timeline_wider_than_the_bucket_cap_is_refused_with_the_arithmetic`: timeline and latency details
- `test_a_bucket_finer_than_an_hour_does_not_exist`: timeline and latency details
- `test_latency_reports_three_percentiles_and_withholds_them_under_the_floor`: timeline and latency details
- `test_the_client_split_names_every_known_client_and_explains_the_api_fallback`: timeline and latency details
- `test_the_screen_ranking_excludes_withheld_routes_from_both_orderings`: timeline and latency details
- `test_naming_more_templates_than_the_cap_is_refused_rather_than_truncated`: caps and paging details
- `test_a_deployment_with_no_registered_route_table_is_refused_with_the_cause`: caps and paging details
- `test_a_person_may_read_their_own_trail_and_it_is_ordered_so_paging_is_total`: caps and paging details
- `test_the_trail_page_is_capped_and_the_cap_is_stated`: caps and paging details
- `test_the_account_trail_404s_an_unknown_account_rather_than_answering_empty`: caps and paging details

`test_usage_tracking.py`

- `test_the_recorder_sits_inside_cors_and_outside_the_router`: middleware placement and allow-list building
- `test_building_the_app_installs_the_real_route_table_as_an_allow_list`: middleware placement and allow-list building
- `test_fastapis_own_documentation_routes_are_left_out_of_the_allow_list`: middleware placement and allow-list building
- `test_a_route_fastapi_never_names_is_recorded_as_the_placeholder`: middleware placement and allow-list building
- `test_the_signed_in_account_reaches_the_middleware_through_scope_state`: recording mechanics
- `test_an_anonymous_request_carries_no_account`: recording mechanics
- `test_the_health_probes_and_the_usage_reads_are_not_recorded`: recording mechanics
- `test_a_handler_that_raises_is_still_recorded_and_still_raises`: recording mechanics
- `test_a_streamed_response_passes_through_byte_for_byte`: recording mechanics
- `test_an_outage_abandons_batches_and_never_reaches_the_buffer_ceiling`: recording mechanics
- `test_get_current_user_writes_only_the_identity_into_scope_state`: recording mechanics
- `test_the_stitch_asks_for_a_connection_and_not_for_a_request`: recording mechanics
- `test_a_designer_may_always_read_their_own_usage`: window caps
- `test_every_answer_states_the_window_cap_rather_than_leaving_it_to_be_discovered`: window caps
- `test_a_window_wider_than_the_cap_is_refused_with_the_number_in_the_sentence`: window caps
- `test_the_collection_method_states_the_consent_default_and_the_losses`: method notice wording
- `test_the_published_method_cannot_claim_consent_the_policy_does_not_require`: method notice wording

`test_weekly_digest_db.py`

- `test_the_scheduler_pass_is_idempotent_and_concurrent_passes_agree`: variants of kept tests
- `test_an_empty_week_sends_nothing`: variants of kept tests
- `test_the_switch_and_the_owner_only_read`: variants of kept tests

`test_weekly_digest_unit.py`

- `test_the_week_is_read_in_india_time_across_the_utc_midnight`: window arithmetic and content details
- `test_the_send_window_is_monday_from_eight_to_midnight_ist`: window arithmetic and content details
- `test_this_week_is_the_seven_days_before_monday_eight_ist`: window arithmetic and content details
- `test_outside_the_window_the_pass_returns_before_any_query`: window arithmetic and content details
- `test_the_subject_names_overdue_only_when_there_is_some`: window arithmetic and content details
- `test_the_html_and_the_text_carry_the_same_figures_and_no_image`: window arithmetic and content details
- `test_the_in_app_line_reads_like_the_subject`: window arithmetic and content details
- `test_the_review_ladder_moved_without_changing`: window arithmetic and content details
- `test_the_digest_counts_the_same_six_record_types_the_queue_lists`: window arithmetic and content details
- `test_and_more_counts_only_the_workshops_listed_by_title`: window arithmetic and content details

`test_workshop_analytics.py`

- `test_a_row_with_no_adoption_status_is_dropped_rather_than_read_as_not_known`: rate arithmetic variants
- `test_money_is_read_off_the_stored_fixed_two_string`: rate arithmetic variants
- `test_only_the_latest_interval_counts_and_the_rest_are_counted_not_dropped`: rate arithmetic variants
- `test_ad_hoc_ranks_below_three_months_so_it_cannot_supersede_a_twelve_month_visit`: rate arithmetic variants
- `test_too_few_workshops_gets_counts_and_no_rate`: rate arithmetic variants
- `test_enough_workshops_but_too_few_outcomes_also_gets_no_rate`: rate arithmetic variants
- `test_a_rate_appears_only_once_both_floors_are_cleared`: rate arithmetic variants
- `test_not_known_is_excluded_from_the_rate_and_reported_beside_it`: rate arithmetic variants
- `test_trial_counts_against_adoption_and_never_for_it`: rate arithmetic variants
- `test_the_adopted_set_matches_the_registry_enum`: rate arithmetic variants
- `test_the_interval_ladder_matches_the_registry_enum`: rate arithmetic variants
- `test_one_workshop_dominating_a_group_puts_the_caution_before_the_number`: caution wording
- `test_one_cluster_dominating_the_archive_is_named_as_a_caution`: caution wording
- `test_a_single_cluster_archive_raises_no_concentration_caution`: caution wording
- `test_the_coverage_caution_leads_and_names_both_numbers`: caution wording
- `test_an_empty_archive_says_so_rather_than_dividing_by_zero`: caution wording
- `test_a_truncated_read_says_the_archive_was_not_read_whole`: caution wording
- `test_grouping_splits_by_craft_cluster_and_state_independently`: grouping and cohort details
- `test_a_workshop_with_no_cluster_is_excluded_from_the_cluster_comparison_and_counted`: grouping and cohort details
- `test_without_a_product_reference_no_survival_curve_is_drawn`: grouping and cohort details
- `test_the_cross_sections_are_computed_even_when_the_cohort_cannot_be`: grouping and cohort details
- `test_a_design_not_revisited_is_not_counted_as_abandoned`: grouping and cohort details
- `test_a_design_tracked_from_three_to_twelve_months_is_followed_by_its_product_reference`: grouping and cohort details
- `test_a_partly_referenced_archive_says_how_many_rows_could_not_join_a_cohort`: grouping and cohort details
- `test_the_same_product_code_in_two_workshops_is_two_designs`: grouping and cohort details
- `test_cost_ratios_are_withheld_below_the_sheet_floor`: cost ratio details
- `test_a_cluster_with_enough_sheets_gets_a_distribution_of_the_price_to_cost_multiple`: cost ratio details
- `test_a_product_priced_below_its_cost_is_counted_and_said_out_loud`: cost ratio details
- `test_an_uncostable_sheet_is_counted_rather_than_treated_as_a_ratio_of_zero`: cost ratio details
- `test_a_cluster_whose_sheets_are_all_uncostable_still_appears_instead_of_vanishing`: cost ratio details
- `test_cost_sheets_on_a_workshop_with_no_cluster_are_counted_not_pooled_into_an_empty_group`: cost ratio details
- `test_a_theme_in_one_workshop_has_not_recurred`: theme and payload details
- `test_a_term_appearing_in_two_workshops_recurs_and_carries_its_examples`: theme and payload details
- `test_an_odia_opportunity_is_tokenised_rather_than_shattered_into_fragments`: theme and payload details
- `test_the_closed_category_list_is_reported_separately_from_the_free_text`: theme and payload details
- `test_revenue_is_reported_at_the_latest_visit_only_and_says_so`: theme and payload details
- `test_a_total_always_carries_the_rows_it_came_from`: theme and payload details
- `test_the_questions_that_cannot_be_answered_are_named_in_the_payload`: theme and payload details
- `test_the_refusals_and_cautions_never_quote_whoever_asked_for_the_feature`: theme and payload details
- `test_no_planned_prototype_count_exists_in_the_registry`: theme and payload details
- `test_the_payload_puts_the_cautions_above_every_figure`: theme and payload details
- `test_the_load_is_three_queries_and_never_one_per_workshop`: query count, performance
- `test_admins_get_past_the_gate`: allowed path and source-text mirrors
- `test_the_route_carries_the_admin_dependency_in_its_source`: allowed path and source-text mirrors
- `test_the_web_mirrors_the_server_gate`: allowed path and source-text mirrors
- `test_the_web_carries_the_same_reader_set`: allowed path and source-text mirrors

`test_workshop_oversight_reassignment.py`

- `test_the_outgoing_designer_is_not_guessed_at_when_two_viewers_would_write_one_name`: variants of the kept rules
- `test_a_designer_who_has_never_opened_their_profile_still_moves_the_promoted_column`: variants of the kept rules
- `test_a_co_designer_can_be_added_without_touching_the_reports_designer`: variants of the kept rules
- `test_a_co_designer_can_be_taken_off_and_the_answer_names_them`: variants of the kept rules
- `test_the_cover_name_is_blanked_on_stage_one_and_nothing_else_on_it_is`: variants of the kept rules
- `test_a_lead_with_no_profile_row_still_moves_the_promoted_column_through_this_door`: variants of the kept rules
- `test_the_workshops_creator_in_the_body_is_a_no_op_rather_than_a_second_grant`: variants of the kept rules
- `test_the_read_the_screen_was_missing_marks_exactly_one_row_as_the_lead`: variants of the kept rules

`test_workshop_oversight_unit.py`

- `test_the_ladder_has_the_three_directorate_tiers_this_feature_is_built_on`: ladder and predicate restatements
- `test_a_regional_director_is_an_officer_and_is_not_an_assigner`: ladder and predicate restatements
- `test_the_assigner_refusal_names_the_screen_an_officer_should_use_instead`: ladder and predicate restatements
- `test_each_directorate_post_fits_its_own_slot_and_an_administrator_fits_both`: ladder and predicate restatements
- `test_every_capacity_the_enum_declares_has_a_role_that_may_hold_it`: ladder and predicate restatements
- `test_the_scope_clause_reads_its_own_relation_and_has_no_creator_arm`: ladder and predicate restatements
- `test_the_read_only_loader_has_no_for_edit_parameter`: ladder and predicate restatements
- `test_an_administrator_holding_a_row_reads_that_workshop`: ladder and predicate restatements
- `test_the_officer_note_doors_exist_and_write_only_feedback`: route shape details
- `test_every_literal_path_is_declared_before_the_workshop_id_route`: route shape details
- `test_the_prefix_is_not_the_one_the_shared_workshop_loader_guards`: route shape details
- `test_a_docx_is_refused_by_extension_before_the_body_is_read`: upload refusal variants
- `test_a_part_with_no_filename_falls_through_to_the_magic_byte_check`: upload refusal variants
- `test_an_empty_upload_is_a_422_naming_the_pro_forma`: upload refusal variants
- `test_a_file_at_exactly_the_limit_is_accepted`: upload refusal variants
- `test_the_upload_door_calls_the_shared_bound_rather_than_counting_bytes_itself`: upload refusal variants
- `test_the_oversight_designer_picker_carries_no_roster_columns`: team write variants and wiring
- `test_every_prefilled_profile_column_resolves_to_a_stage_the_registry_declares`: team write variants and wiring
- `test_the_three_states_nobody_outside_the_workshop_is_holding_are_not_refused`: team write variants and wiring
- `test_the_closed_set_is_derived_from_the_review_loop_and_not_typed_out`: team write variants and wiring
- `test_the_designer_prefill_never_falls_back_to_the_actor`: team write variants and wiring
- `test_both_designer_write_paths_go_through_the_one_extracted_prefill`: team write variants and wiring
- `test_the_designer_reassignment_merges_rather_than_replacing_stage_one`: team write variants and wiring
- `test_the_validation_stays_outside_the_transaction_it_would_read_through`: team write variants and wiring
- `test_naming_the_officer_who_already_holds_a_capacity_writes_nothing`: team write variants and wiring
- `test_a_filed_report_refuses_the_whole_team_write_in_the_same_words_as_the_single_one`: team write variants and wiring
- `test_the_whole_team_write_refuses_a_lead_who_is_not_on_the_workshop_before_it_reads_anything`: team write variants and wiring
- `test_taking_every_designer_off_a_workshop_removes_them_and_takes_the_name_off_too`: team write variants and wiring
- `test_a_workshop_that_names_nobody_is_not_written_to_when_the_set_is_already_empty`: team write variants and wiring
- `test_the_empty_set_clears_the_name_through_the_stage_and_never_through_the_column`: team write variants and wiring
- `test_the_name_is_taken_off_stage_one_with_a_write_the_registry_cannot_put_back`: team write variants and wiring
- `test_removing_a_co_designer_is_allowed_and_does_not_restamp_the_report`: team write variants and wiring
- `test_adding_a_co_designer_validates_only_the_added_id_and_leaves_the_lead_alone`: team write variants and wiring
- `test_moving_the_lead_is_the_one_thing_that_copies_a_profile_onto_the_workshop`: team write variants and wiring
- `test_the_creator_is_dropped_from_the_body_rather_than_refused`: team write variants and wiring
- `test_the_first_designer_on_a_workshop_nobody_has_ever_led_is_promoted`: team write variants and wiring
- `test_the_oversight_create_door_goes_through_the_shared_opener`: team write variants and wiring
- `test_the_third_door_does_not_widen_the_creator_set_it_bypasses`: team write variants and wiring
- `test_the_staffing_filter_counts_a_blank_designer_name_as_unstaffed`: team write variants and wiring
- `test_every_administrator_tier_may_be_named_to_either_slot`: appointment variants
- `test_a_directorate_post_is_still_refused_the_other_slot_with_a_422`: appointment variants
- `test_a_swap_between_the_slots_is_judged_on_where_it_lands`: appointment variants
- `test_an_account_problem_and_a_staffing_problem_arrive_together_as_a_422`: appointment variants
- `test_the_inspector_routes_import_the_assigner_door_rather_than_declaring_a_second_one`: source sweeps
- `test_the_oversight_feature_writes_no_viewer_row_except_through_the_named_designer_helper`: source sweeps
- `test_the_sweep_actually_reaches_the_files_it_is_defending`: source sweeps

### Parametrize lists cut down

- `test_designer_profile_location.py::test_a_month_outside_the_band_is_a_422_naming_the_field`: 4 to 3 cases

### Kept

- `test_badges.py`: KEEP 1: badges need a signed-in caller, never leak across callers or roles, and honour password holds; KEEP 3: each badge member is its old body when its guard admits the caller; 6 of 10 tests kept
- `test_completion_matrix_scope.py`: KEEP 2: completion counts answers, ignores blanks, and the scoped and unscoped matrices agree; 4 of 9 tests kept
- `test_designer_empanelment_auto.py`: KEEP 1: allow-listed designers are empanelled once, never revived, one row under races; KEEP 1: admitting empanels only designers; waiting and barred rows are not empanelled; KEEP 1: suspensions and revocations flow both ways and are never undone by restores; KEEP 1: ending an empanelment leaves an admin's access alone; 15 of 28 tests kept
- `test_designer_prefill_contract.py`: KEEP 3: the wire body accepts every prefilled column and no column is wider than its stage box; 2 of 12 tests kept
- `test_designer_prefill_workshop.py`: KEEP 1: the prefill route refuses what the workshop loader refuses; KEEP 2: the prefill source is the lead, the named designer, then the creator; 4 of 12 tests kept
- `test_designer_profile_location.py`: KEEP 2: addresses round-trip, no coordinate is invented, and bad bodies are refused; KEEP 3: months out of band are refused and can be retracted; KEEP 3: the wire body carries every column the serializer reads; 7 of 22 tests kept
- `test_designer_roster.py`: KEEP 1: the designer roster gates sign-in and never promotes or demotes by itself; KEEP 1: only admins read the roster; deletes suspend and keep records; duplicates are refused; KEEP 1: profiles need an empanelment number and belong to their designer or an admin; KEEP 2: a workshop carries the named designer's details, refuses unadmitted designers, and keeps a copy; KEEP 1: Gmail spellings are one mailbox and cannot walk around a revocation; 26 of 49 tests kept
- `test_designer_roster_names.py`: KEEP 1: no Google display name reaches the roster and the name path never revives a suspension; 2 of 15 tests kept
- `test_dw_inspector_scope.py`: KEEP 1: inspectors see only workshops they were assigned, read-only; KEEP 1: inspectors cannot delete, report, export, save or regrant, and see no transcripts; KEEP 1: inspection and viewer rows never stand in for each other; KEEP 1: assignment rules and immediate removal; KEEP 2: correction suggestions are written only by assigned inspectors, never edited or deleted; 26 of 37 tests kept
- `test_dw_inspector_scope_gate.py`: KEEP 1: tiers without inspections, non-assigners and inspectors are refused before the database; KEEP 1: inspection, viewer and oversight scopes never satisfy one another; 8 of 22 tests kept
- `test_oversight_create_craft_unit.py`: KEEP 2: an inactive craft is refused before anything is opened; 1 of 6 tests kept
- `test_oversight_roster_paging.py`: KEEP 5: the roster pages to its last artisan; 1 of 2 tests kept
- `test_public_census.py`: KEEP 1: the public census needs no token and can carry no name, id or new field; KEEP 2: a failing count is withheld, never published as zero or stale; 7 of 24 tests kept
- `test_usage_metrics.py`: KEEP 1: thin buckets are withheld; KEEP 1: aggregates and trails are refused below their tier and to non-consenting subjects; 5 of 16 tests kept
- `test_usage_tracking.py`: KEEP 1: usage events record the template, never the path or the name; KEEP 5: a failing recorder or database never reaches a request; KEEP 1: aggregates refuse designers, never emit user ids, and withhold thin screens; 8 of 25 tests kept
- `test_weekly_digest_db.py`: KEEP 1: digests go once to the eligible, honour opt-outs and bars, and respect scope; KEEP 2: old summaries are purged; 8 of 11 tests kept
- `test_weekly_digest_unit.py`: KEEP 1: the kill switch beats force and every title is escaped; 2 of 12 tests kept
- `test_workshop_analytics.py`: KEEP 5: a withheld rate is None and never zero; KEEP 1: a deleted workshop never reaches the comparison; KEEP 1: everyone below admin is refused and regional directors read only their posts; 4 of 50 tests kept
- `test_workshop_oversight_reassignment.py`: KEEP 2: reassignment moves access and names correctly, never writes the officer's name, refuses orphaning the lead; 8 of 16 tests kept
- `test_workshop_oversight_unit.py`: KEEP 1: who is an officer and who may assign; KEEP 1: officers see only workshops they hold a row on, re-checked behind the dependency; KEEP 1: every oversight route stands behind a door and officers only read; KEEP 1: the artisan upload is bounded; KEEP 2: filed reports refuse reassignment; team writes are one transaction and never wholesale; KEEP 1: appointment separation rules; 22 of 68 tests kept

## Design workshop access, approvals, grants, review loop and viewers

23 files and 444 tests before; 22 files and 174 tests after.

### Deleted files

- `test_design_workshop_creation_path.py`: source-text checks of creation sites (8 tests)

### Deleted tests

`test_design_workshop_access_decide_guard.py`

- `test_the_row_is_loaded_with_the_requester_joined`: loader and allowed variants
- `test_an_ordinary_designer_is_still_refusable`: loader and allowed variants
- `test_the_creator_arm_is_asked_the_same_way`: loader and allowed variants

`test_design_workshop_access_gate.py`

- `test_a_designer_may_ask`: allowed paths
- `test_a_researcher_may_ask_too_because_the_role_is_checked_at_the_grant`: allowed paths
- `test_an_admin_reaches_the_queue`: allowed paths
- `test_an_unknown_status_filter_is_refused_before_the_query`: filter validation

`test_design_workshop_access_requests.py`

- `test_a_designer_can_ask_to_join_a_workshop_they_scanned`: allowed paths and display details
- `test_the_upper_case_identifier_a_card_shows_is_still_found`: allowed paths and display details
- `test_nothing_is_filed_for_somebody_who_can_already_open_the_workshop`: allowed paths and display details
- `test_a_code_that_does_not_check_out_is_refused_out_loud`: allowed paths and display details
- `test_the_pending_filter_is_the_default_and_a_decided_row_leaves_it`: allowed paths and display details
- `test_the_queue_says_when_it_was_not_truncated`: allowed paths and display details
- `test_granting_leaves_the_viewers_already_on_the_workshop_alone`: allowed paths and display details
- `test_an_admin_can_reverse_their_own_refusal`: allowed paths and display details
- `test_refusing_somebody_who_already_has_access_is_a_conflict_not_a_lie`: allowed paths and display details
- `test_deciding_a_request_that_does_not_exist_is_a_404`: allowed paths and display details
- `test_a_scanned_code_shows_the_workshop_title_to_somebody_without_access`: allowed paths and display details

`test_design_workshop_approvals.py`

- `test_the_rule_seven_module_does_not_name_the_inspection_scope`: decision graph restatements
- `test_five_decision_edges_and_each_names_its_route`: decision graph restatements
- `test_a_handed_on_report_loses_every_header_edge_and_a_legacy_one_keeps_them`: decision graph restatements
- `test_presubmission_clears_the_sign_off_and_stamps_the_hand_in`: decision graph restatements
- `test_the_closed_inspection_sentence_is_true_of_each_state`: decision graph restatements
- `test_the_loader_and_the_two_exempt_doors_carry_the_freeze`: decision graph restatements
- `test_a_withdrawal_needs_a_sentence_and_clears_every_sign_off_key`: plan details covered by the database tests
- `test_a_return_from_the_office_is_guarded_on_the_hand_on`: plan details covered by the database tests
- `test_a_return_without_approval_is_the_send_back_marked_as_the_authoritys`: plan details covered by the database tests
- `test_a_hand_on_logs_approved_with_its_prefix_and_defaults_the_office`: plan details covered by the database tests
- `test_every_column_the_plans_name_exists`: schema and view details
- `test_the_decision_history_decodes_every_kind`: schema and view details
- `test_the_decision_view_offers_exactly_what_the_state_allows`: schema and view details
- `test_the_certification_lines`: schema and view details

`test_design_workshop_approvals_db.py`

- `test_the_queue_and_the_count_answer_the_authority`: queue listing
- `test_an_authority_member_in_a_director_post_is_not_barred`: allowed path
- `test_the_authority_can_send_back_without_approving`: variant of the send-back tests
- `test_a_legacy_submitted_report_has_nothing_to_withdraw`: legacy no-op

`test_design_workshop_data.py`

- `test_every_entity_in_the_registry_becomes_a_table`: table shaping details
- `test_a_table_knows_which_stage_it_came_from_and_whether_it_repeats`: table shaping details
- `test_column_keys_are_the_registry_keys_and_never_the_labels`: table shaping details
- `test_a_declared_unit_reaches_the_column`: table shaping details
- `test_deprecated_fields_get_no_column`: table shaping details
- `test_the_two_fields_added_on_2026_08_30_are_columns`: table shaping details
- `test_an_unsynced_local_media_reference_is_kept_and_counted`: table shaping details
- `test_an_enum_cell_is_the_label_and_not_the_token`: table shaping details
- `test_every_row_carries_the_workshop_identity`: table shaping details
- `test_rows_are_used_in_the_order_given_and_never_re_sorted`: table shaping details
- `test_a_custom_column_is_keyed_by_id_and_never_by_the_prompt`: table shaping details
- `test_a_RETIRED_custom_field_keeps_its_column_and_is_marked`: table shaping details
- `test_custom_answers_with_their_definition_are_flattened`: table shaping details
- `test_a_custom_boolean_and_a_custom_list_are_readable_in_a_cell`: table shaping details

`test_design_workshop_data_access.py`

- `test_this_file_still_covers_every_tier_that_exists`: set restatements
- `test_the_view_set_is_exactly_the_three_roles_the_owner_named`: set restatements
- `test_the_export_set_is_admin_and_master_admin`: set restatements
- `test_for_download_collapses_viewing_into_exporting`: set restatements
- `test_the_capability_flags_do_not_make_a_scope_restricted`: set restatements
- `test_the_web_declares_the_same_view_set`: source-text mirrors of the web
- `test_the_web_declares_the_same_export_set`: source-text mirrors of the web
- `test_both_spellings_of_the_workshop_tag_are_typed`: vocabulary and bucket details
- `test_misc_keeps_its_old_reading_for_an_account_without_the_capability`: vocabulary and bucket details
- `test_the_design_workshop_media_branch_reads_both_columns`: vocabulary and bucket details
- `test_the_map_vocabulary_is_still_five_and_search_is_six`: vocabulary and bucket details
- `test_the_default_vocabulary_still_refuses_the_sixth_bucket`: vocabulary and bucket details
- `test_the_bucket_name_folds_case_and_comes_back_canonical`: vocabulary and bucket details
- `test_the_five_lower_case_buckets_are_unchanged_by_the_fold`: vocabulary and bucket details
- `test_the_craft_filter_reaches_through_the_link_tables`: search and sheet plan details
- `test_a_free_text_query_covers_every_promoted_column_and_the_stage_answers`: search and sheet plan details
- `test_a_media_file_is_named_by_the_stage_row_that_cites_it`: search and sheet plan details
- `test_a_row_from_a_newer_registry_is_skipped_rather_than_guessed_at`: search and sheet plan details
- `test_the_sheet_plan_names_every_table_it_could_not_show`: search and sheet plan details
- `test_an_entity_with_no_rows_is_reported_as_empty_not_omitted`: search and sheet plan details

`test_design_workshop_designer_scope.py`

- `test_the_LEAD_is_whose_name_reaches_the_report_and_the_co_designers_does_not`: lead and seeding details
- `test_a_body_that_ticks_names_but_names_no_lead_seeds_the_FIRST_TICKED`: lead and seeding details
- `test_naming_the_admin_THEMSELVES_writes_no_viewer_row`: lead and seeding details
- `test_the_eligibility_rule_does_not_adjudicate_the_CREATORS_OWN_standing`: lead and seeding details
- `test_an_admin_who_is_a_stranger_to_the_workshop_still_sees_it`: allowed paths
- `test_the_master_admin_sees_a_workshop_with_no_designers_on_it_at_all`: allowed paths
- `test_the_old_single_designer_body_still_grants_and_still_seeds`: legacy body and allowed variants
- `test_a_body_that_names_nobody_is_still_a_legal_create`: legacy body and allowed variants
- `test_a_ticked_designer_can_adopt_their_offline_fieldwork_into_the_admins_workshop`: legacy body and allowed variants

`test_design_workshop_designer_scope_gate.py`

- `test_an_admin_and_the_master_admin_get_no_clause_at_all`: allowed paths
- `test_the_scope_and_the_search_box_do_not_collide`: allowed paths
- `test_an_admin_needs_neither_a_grant_nor_to_have_created_it`: allowed paths
- `test_the_create_route_grants_through_the_viewer_table_and_invents_no_second_one`: wiring checks
- `test_the_list_and_the_read_consult_the_same_one_table`: wiring checks

`test_design_workshop_gate.py`

- `test_the_designer_set_may_run_a_workshop`: allowed paths, wording and mirrors
- `test_an_admin_and_a_master_admin_may_start_a_workshop`: allowed paths, wording and mirrors
- `test_the_refusal_names_who_can_create_one_and_what_to_do_instead`: allowed paths, wording and mirrors
- `test_creating_is_strictly_narrower_than_running`: allowed paths, wording and mirrors
- `test_the_create_route_carries_the_create_gate_and_only_that_one`: allowed paths, wording and mirrors
- `test_the_designer_gate_still_stands_where_this_docstring_says_it_does`: allowed paths, wording and mirrors
- `test_a_designer_keeps_every_other_capability_inside_a_workshop`: allowed paths, wording and mirrors
- `test_the_two_surfaces_declare_the_same_set`: allowed paths, wording and mirrors

`test_design_workshop_grant_concurrency.py`

- `test_a_redemption_leaves_a_viewer_it_has_never_heard_of_alone`: variants of the kept rules
- `test_a_later_valid_scan_clears_the_provisional_foothold_it_upgrades`: variants of the kept rules
- `test_an_ordinary_full_grant_deletes_no_foothold_and_says_nothing_about_it`: variants of the kept rules
- `test_a_cancelled_request_gives_the_seat_back_too`: variants of the kept rules
- `test_the_compensation_does_not_replace_the_failure_it_is_compensating_for`: variants of the kept rules

`test_design_workshop_grant_gate.py`

- `test_a_perfectly_formed_card_reaches_the_database_which_is_the_whole_point`: allowed paths
- `test_anybody_signed_in_may_present_a_card`: allowed paths
- `test_a_designer_may_ask_for_a_single_use_card`: allowed paths
- `test_a_record_tag_posted_to_the_join_door_is_refused_from_the_body_alone`: door mix-up variants
- `test_a_join_card_posted_to_the_ask_door_is_refused_from_the_body_alone`: door mix-up variants

`test_design_workshop_grant_tokens.py`

- `test_the_record_type_enum_matches_the_code_letters`: grammar and routing details
- `test_a_join_card_is_sixty_characters_and_survives_a_round_trip`: grammar and routing details
- `test_a_record_tag_scanned_at_the_join_door_is_sent_to_the_right_place`: grammar and routing details
- `test_a_provisional_holder_redelivering_the_same_card_gets_the_first_answer_back`: redemption bookkeeping variants
- `test_a_member_scanning_the_card_at_the_wall_does_not_burn_the_invitation`: redemption bookkeeping variants
- `test_the_creator_and_an_admin_are_already_members_too`: redemption bookkeeping variants
- `test_a_full_redemption_writes_one_viewer_row_for_one_account_and_nothing_else`: redemption bookkeeping variants
- `test_the_offline_evidence_is_all_recorded_and_none_of_it_decides_anything`: redemption bookkeeping variants
- `test_a_card_supersedes_an_administrators_earlier_refusal_and_says_so`: redemption bookkeeping variants
- `test_an_admin_may_print_a_card_for_a_group`: allowed paths
- `test_a_designer_on_the_workshop_may_print_a_single_use_card`: allowed paths
- `test_a_card_cannot_be_printed_for_a_record_that_has_no_membership_to_grant`: allowed paths
- `test_an_admin_is_not_capped`: allowed paths
- `test_a_card_always_has_an_end_date`: allowed paths

`test_design_workshop_provisional_isolation.py`

- `test_the_queue_reports_the_foothold_in_its_own_field`: queue and grant variants
- `test_granting_promotes_the_late_comer_and_clears_the_foothold`: queue and grant variants
- `test_a_full_member_can_still_be_refused_without_a_foothold_in_the_way`: queue and grant variants

`test_design_workshop_review_loop.py`

- `test_draft_is_entry_only`: graph restatements and wording
- `test_submitted_is_reachable_only_from_approved`: graph restatements and wording
- `test_approved_is_reachable_only_from_pre_submission`: graph restatements and wording
- `test_archived_is_not_reachable_from_approved`: graph restatements and wording
- `test_every_refusal_names_the_next_move`: graph restatements and wording
- `test_a_dead_end_refusal_does_not_print_an_empty_list`: graph restatements and wording
- `test_a_no_op_is_never_a_refusal`: graph restatements and wording
- `test_presubmission_header_spends_exactly_one_round`: plan internals
- `test_presubmission_header_clears_the_decision_cache`: plan internals
- `test_the_cleared_keys_are_exactly_the_cached_decision`: plan internals
- `test_a_send_back_makes_exactly_three_writes_and_names_one_row`: plan internals
- `test_the_workshop_write_is_records_review_update_verbatim`: plan internals
- `test_review_update_is_imported_inside_the_function_and_not_at_module_level`: plan internals
- `test_the_review_log_row_uses_a_recordstatus_token_that_exists_in_both_enums`: plan internals
- `test_every_review_log_status_a_plan_builder_writes_is_a_recordstatus_token`: plan internals
- `test_the_wire_cap_and_the_plan_cap_are_the_same_object`: plan internals
- `test_an_unknown_stage_key_is_refused_and_an_unknown_field_key_is_not`: plan internals
- `test_the_skew_matches_the_other_two_ledgers`: schema meta checks
- `test_every_column_the_plans_name_exists_in_the_schema`: schema meta checks
- `test_the_feedback_table_declares_the_two_clocks_and_the_restrict_actor`: schema meta checks
- `test_the_workshop_carries_the_cache_and_the_counter`: schema meta checks
- `test_the_queue_index_matches_the_query_the_queue_makes`: schema meta checks
- `test_feedback_payload_is_synchronous_and_reads_the_name_off_the_row`: source and wiring sweeps
- `test_the_pure_module_touches_no_database`: source and wiring sweeps
- `test_the_loop_module_does_not_name_the_inspection_predicates`: source and wiring sweeps
- `test_the_feedback_ledger_is_not_a_fifth_write_only_table`: source and wiring sweeps
- `test_resubmits_is_keyword_only_and_defaults_to_refusing`: source and wiring sweeps
- `test_the_resubmission_arm_asks_the_caller_and_not_the_room`: source and wiring sweeps
- `test_exactly_three_call_sites_and_only_the_designer_route_claims_the_party`: source and wiring sweeps
- `test_the_promoted_columns_are_written_by_id_and_never_under_the_status_predicate`: source and wiring sweeps
- `test_revision_skip_fields_is_unchanged_by_this_wave`: source and wiring sweeps
- `test_records_py_is_unchanged_by_this_wave`: source and wiring sweeps
- `test_the_stage_registry_did_not_move`: source and wiring sweeps
- `test_the_loop_module_is_importable_by_name`: source and wiring sweeps

`test_design_workshop_roster_import.py`

- `test_the_designer_door_is_the_stage_write_door_and_the_officers_pipeline`: wiring and naming
- `test_the_router_is_mounted`: wiring and naming
- `test_the_pro_forma_names_the_workshop`: wiring and naming

`test_design_workshop_search_text.py`

- `test_an_enum_is_stored_as_its_LABEL_and_not_as_the_token`: rendering details
- `test_rich_text_is_flattened_to_the_words_inside_it`: rendering details
- `test_numbers_and_dates_are_left_out_because_the_rendering_is_not_what_a_person_types`: rendering details
- `test_the_column_is_deduplicated_and_deterministic`: rendering details
- `test_a_row_with_nothing_text_shaped_renders_the_empty_string`: rendering details
- `test_a_designers_own_question_is_searchable`: rendering details
- `test_a_custom_choice_is_stored_as_the_designers_own_label`: rendering details
- `test_a_custom_multi_choice_renders_every_option_it_holds`: rendering details
- `test_a_stage_is_named_with_its_number_first`: stage naming
- `test_an_unknown_stage_key_is_returned_as_itself`: stage naming
- `test_no_third_writer_of_a_stage_entry_has_appeared`: source sweeps
- `test_both_clients_cap_the_named_stages_at_the_same_number`: source sweeps
- `test_both_writers_name_the_column_in_their_own_source`: source sweeps

`test_design_workshop_send_back_guard.py`

- `test_the_guard_still_lets_a_second_officer_send_back_an_already_sent_back_report`: allowed path
- `test_the_status_predicate_is_derived_from_the_review_loop_and_not_typed_out`: derivation detail

`test_design_workshop_viewers.py`

- `test_a_granted_colleague_finds_the_workshop_in_the_list`: list and display variants
- `test_the_grant_scope_survives_a_search`: list and display variants
- `test_a_viewer_row_names_the_person_it_admits`: list and display variants
- `test_naming_the_creator_is_harmless`: list and display variants
- `test_eligible_viewers_offers_only_accounts_that_could_actually_open_a_workshop`: picker details
- `test_the_search_matches_a_name_as_well_as_an_email`: picker details
- `test_a_search_term_postgres_cannot_hold_is_an_empty_answer_not_a_500`: picker details
- `test_the_answer_says_when_the_list_was_cut_and_says_nothing_when_it_was_not`: picker details
- `test_a_cut_roster_read_is_reported_instead_of_dropping_designers_in_silence`: picker details
- `test_the_picker_is_ordered_by_name_and_both_clients_depend_on_that`: picker details
- `test_accounts_that_share_a_name_come_back_in_one_stable_order`: picker details
- `test_a_whitespace_only_search_is_the_same_as_no_search_at_all`: picker details
- `test_the_roster_read_cap_is_its_own_number_and_stays_a_backstop`: picker details
- `test_a_designer_whose_address_is_stored_shouting_is_offered_and_may_be_granted`: picker details
- `test_an_empanelled_designer_awaiting_approval_is_still_offered`: picker details
- `test_the_master_admin_is_exempt_from_the_allow_list_here_too`: picker details
- `test_the_break_glass_is_the_configured_address_too_and_not_only_the_role`: picker details
- `test_a_designer_refused_by_both_tables_is_told_about_both_screens`: picker details
- `test_a_role_that_can_never_hold_a_viewer_row_gets_one_sentence_and_not_two`: picker details
- `test_the_barred_read_is_a_cut_list_with_a_cap_of_its_own`: picker details
- `test_eligible_viewers_is_not_swallowed_by_the_workshop_id_route`: picker details
- `test_a_granted_colleague_sees_the_workshops_questionnaire_in_the_list`: allowed questionnaire paths
- `test_the_questionnaire_scope_survives_a_search`: allowed questionnaire paths
- `test_an_unattached_questionnaire_stays_the_owners_alone`: allowed questionnaire paths
- `test_mine_only_still_means_mine`: allowed questionnaire paths
- `test_a_granted_colleague_may_read_the_sittings_and_download_the_workbook`: allowed questionnaire paths

`test_design_workshops.py`

- `test_money_is_grouped_the_indian_way`: value formatting
- `test_negative_money_keeps_its_sign_outside_the_symbol`: value formatting
- `test_unparseable_money_prints_verbatim_rather_than_vanishing`: value formatting
- `test_dates_print_as_a_person_writes_them`: value formatting
- `test_enums_print_their_label_not_their_token`: value formatting
- `test_multi_enum_joins_labels`: value formatting
- `test_booleans_print_as_yes_and_no`: value formatting
- `test_units_are_appended`: value formatting
- `test_large_plain_numbers_are_grouped_too`: value formatting
- `test_empty_values_print_nothing_never_the_word_none`: value formatting
- `test_geo_prints_readable_coordinates`: value formatting
- `test_every_template_is_choosable_and_distinct`: template details
- `test_an_unknown_template_falls_back_rather_than_raising`: template details
- `test_every_template_section_names_exactly_one_thing`: template details
- `test_every_stage_key_a_template_names_exists`: template details
- `test_the_compact_template_admits_only_basic_fields`: template details
- `test_cover_rows_come_from_the_cover_field_role`: template details
- `test_a_collection_becomes_a_table_with_its_declared_columns`: template details
- `test_table_column_widths_always_sum_to_one_hundred`: template details
- `test_headline_counts_are_derived_not_typed`: template details
- `test_a_tier_capped_template_omits_standard_fields`: template details
- `test_report_generation_and_archive_stages_never_print`: template details
- `test_warnings_name_the_stage_and_the_missing_fields`: template details
- `test_the_document_carries_the_template_palette_unless_one_is_supplied`: template details
- `test_every_entity_the_registry_declares_is_reachable_by_some_template`: template details
- `test_builder_is_deterministic`: template details
- `test_row_labels_fall_back_through_label_field_then_text_then_ordinal`: template details
- `test_a_heading_taken_from_free_text_is_cut_at_a_sentence_not_at_a_byte`: heading and warning formatting
- `test_a_heading_with_no_sentence_short_enough_is_elided_on_a_word_boundary`: heading and warning formatting
- `test_a_decimal_point_is_not_the_end_of_a_sentence`: heading and warning formatting
- `test_a_short_answer_is_left_exactly_as_it_is`: heading and warning formatting
- `test_short_warning_lists_are_carried_whole`: heading and warning formatting
- `test_a_long_warning_list_drops_whole_warnings_and_says_how_many`: heading and warning formatting
- `test_a_single_warning_wider_than_the_budget_is_marked_rather_than_passed_off_whole`: heading and warning formatting
- `test_a_semicolon_inside_a_warning_does_not_split_it_on_the_designers_screen`: heading and warning formatting
- `test_the_preview_carries_both_halves_of_the_page_geometry`: heading and warning formatting
- `test_the_preview_reports_the_documents_own_margin_and_not_a_constant`: heading and warning formatting
- `test_the_edit_reaches_exactly_what_the_create_reaches`: edit-path restatements
- `test_the_shared_column_list_still_spells_the_create_loop_it_replaced`: edit-path restatements
- `test_every_key_the_header_serialises_is_either_writable_or_refused_by_name`: edit-path restatements
- `test_a_blank_box_clears_the_column_rather_than_storing_an_empty_string`: edit-path restatements
- `test_a_date_this_server_cannot_read_is_refused_rather_than_clearing_the_column`: edit-path restatements
- `test_the_edit_body_inherits_the_creates_bounds_rather_than_restating_them`: edit-path restatements
- `test_an_edit_does_not_rewrite_the_designer_details_from_a_since_changed_profile`: edit-path restatements

`test_dw_review_aids_db.py`

- `test_an_inspector_sends_back_with_several_notes`: variants and listing details
- `test_the_approver_sends_back_with_a_tray`: variants and listing details
- `test_an_inspector_clears_a_round_and_the_approver_sees_it`: variants and listing details
- `test_an_assistant_director_files_a_note_marked_with_the_post`: variants and listing details
- `test_the_inspection_list_groups_and_scores_its_rows`: variants and listing details
- `test_the_monitored_list_scores_its_rows`: variants and listing details
- `test_an_unchanged_report_is_served_from_the_stored_file`: variants and listing details
- `test_the_rows_behind_the_answers`: variants and listing details

`test_dw_review_aids_unit.py`

- `test_a_note_is_fresh_only_when_its_stage_was_written_after_it`: helper details covered by the database tests
- `test_a_whole_report_note_on_an_untouched_report_reads_untouched`: helper details covered by the database tests
- `test_verdicts_name_only_the_current_round`: helper details covered by the database tests
- `test_the_cleared_filter`: helper details covered by the database tests
- `test_sort_and_filter_values_are_checked`: helper details covered by the database tests
- `test_a_batch_files_every_note_and_moves_nothing`: helper details covered by the database tests
- `test_a_send_back_batch_marks_one_row_as_the_send_back`: helper details covered by the database tests
- `test_a_directors_note_carries_its_post_and_only_a_directors_post`: helper details covered by the database tests
- `test_the_send_back_batch_plans_write_the_three_tables`: helper details covered by the database tests
- `test_the_approvers_revise_takes_a_batch_without_a_sentence`: helper details covered by the database tests
- `test_the_approvers_withdrawal_with_a_batch_clears_the_approval`: helper details covered by the database tests
- `test_the_report_object_key_is_per_workshop_and_export`: helper details covered by the database tests
- `test_the_purge_keeps_a_year_after_deletion`: helper details covered by the database tests

### Parametrize lists cut down

- `test_design_workshop_access_gate.py::test_a_bad_code_is_refused_before_the_database_is_asked_anything`: 5 to 3 cases
- `test_design_workshop_grant_gate.py::test_a_damaged_card_is_refused_before_the_database_is_asked_anything`: 8 to 3 cases
- `test_design_workshop_grant_tokens.py::test_a_damaged_or_foreign_card_is_refused_by_the_grammar_alone`: 8 to 3 cases
- `test_design_workshop_viewers.py::test_an_ineligible_account_is_a_422_that_names_it`: 4 to 3 cases
- `test_design_workshops.py::test_a_stored_non_finite_number_is_never_dressed_up_as_an_amount`: 5 to 3 cases

### Kept

- `test_design_workshop_access_decide_guard.py`: KEEP 1: an admin or an existing viewer cannot be refused access by a stale request; 2 of 5 tests kept
- `test_design_workshop_access_gate.py`: KEEP 1: only an admin reads or decides the access queue; KEEP 3: bad codes, foreign codes and unknown decisions are refused before the database; 4 of 8 tests kept
- `test_design_workshop_access_requests.py`: KEEP 1: a valid code alone admits nobody, requests do not jump the queue or leak, designers cannot decide; KEEP 2: grants write a real viewer row, refusals stand, re-requests reuse the row; KEEP 1: the title preview needs sign-in and hides deleted workshops; 10 of 21 tests kept
- `test_design_workshop_approvals.py`: KEEP 1: the approving authority, rule seven, the freeze and guarded approvals; KEEP 2: round zero is refused, plans write only real statuses, the migration carries its checks; KEEP 1: every approvals route stands behind the authority; 8 of 22 tests kept
- `test_design_workshop_approvals_db.py`: KEEP 1: approvals on a real database: authority, freeze, audit, races; 13 of 17 tests kept
- `test_design_workshop_data.py`: KEEP 2: media never prints as a URL; rows are never invented or dropped; 4 of 18 tests kept
- `test_design_workshop_data_access.py`: KEEP 1: export is narrower than view and the capability never widens other sets; KEEP 1: the taxonomy is hidden and deleted workshops never return from search; KEEP 1: a withheld workbook names what it is missing; 8 of 28 tests kept
- `test_design_workshop_designer_scope.py`: KEEP 1: ticked designers are granted, and one ineligible id refuses the whole create; KEEP 1: unticked designers cannot list, read, search or reach stages, and cannot tell it exists; KEEP 1: an unticked designer cannot adopt fieldwork into the workshop; 10 of 19 tests kept
- `test_design_workshop_designer_scope_gate.py`: KEEP 1: designers are scoped in the query, cannot widen it, and lose access at once; 7 of 12 tests kept
- `test_design_workshop_gate.py`: KEEP 1: everyone outside the designer set is refused running and starting a workshop by the route; 2 of 10 tests kept
- `test_design_workshop_grant_concurrency.py`: KEEP 2: concurrent redemptions and grants settle to one row and give seats back on failure; 4 of 9 tests kept
- `test_design_workshop_grant_gate.py`: KEEP 1: damaged cards are refused before the database, never echoed, and only admins mint group cards; 4 of 9 tests kept
- `test_design_workshop_grant_tokens.py`: KEEP 1: join cards are random, never leak the secret, and forged, revoked or foreign cards write nothing; KEEP 2: expiry and single-use seats hold; KEEP 1: ineligible scanners spend no seat and a read fault is not ineligibility; KEEP 1: only admins print group cards, strangers see a 404, non-admins are capped; 17 of 31 tests kept
- `test_design_workshop_provisional_isolation.py`: KEEP 1: a provisional foothold grants nothing beyond capture and refusing removes it; 5 of 8 tests kept
- `test_design_workshop_review_loop.py`: KEEP 2: the status graph is complete, decisions cannot be made by a header patch, unknown states fail closed; KEEP 2: decisions never enter stage data, writes name one row, bad notes and future clocks are refused; KEEP 2: the enum migrations are additive and match the model; KEEP 3: the feedback payload has the keys the clients decode; KEEP 1: an inspector still cannot edit others' records; 14 of 48 tests kept
- `test_design_workshop_roster_import.py`: KEEP 1: roster import refuses outsiders and workshops without a venue, and is recorded; 3 of 6 tests kept
- `test_design_workshop_search_text.py`: KEEP 1: contacts, identity numbers and media never reach the search column; KEEP 5: a typed answer is findable; 7 of 20 tests kept
- `test_design_workshop_send_back_guard.py`: KEEP 2: a send-back is guarded on status and rolls back with its suggestion; 3 of 5 tests kept
- `test_design_workshop_viewers.py`: KEEP 1: grants open and write a workshop but never delete or re-grant; creators keep theirs; KEEP 3: the viewer set is replaced idempotently and bad ids are refused; KEEP 1: barred accounts are never offered or granted; only admins administer viewers; KEEP 1: questionnaire access follows the grant and ends with the workshop; 16 of 42 tests kept
- `test_design_workshops.py`: KEEP 2: non-finite numbers and media never print as values; KEEP 2: documents always build and never silently drop a filled field; KEEP 2: non-ASCII warnings never crash the response; KEEP 2: header edits write only what they name, refuse immutable and decision fields, and need edit rights; KEEP 5: paging never repeats or skips and oversized pages are refused; 19 of 63 tests kept
- `test_dw_review_aids_db.py`: KEEP 2: note trays are atomic, verdicts respect notes, rounds are copied; KEEP 1: approvers read files and fingerprints follow the viewer; KEEP 2: stored reports are purged when stale or deleted; 11 of 19 tests kept
- `test_dw_review_aids_unit.py`: KEEP 2: batches are refused whole, empty revisions are refused, snapshots carry no provenance; 3 of 16 tests kept

## Stages, custom sections, ratings, reviews, tasks and workshop scope

36 files and 616 tests before; 32 files and 223 tests after.

### Deleted files

- `test_stage19_attendance.py`: registry shape of one stage (7 tests)
- `test_terms_clause_parity.py`: wording parity of two agreement copies (5 tests)
- `test_walkthrough_fields_parity.py`: source-text wording parity of guide text across clients (10 tests)
- `test_workshop_code_letters.py`: source-text comparison of client constants and wording (4 tests)

### Deleted tests

`test_batch_timezone.py`

- `test_the_zone_the_queue_falls_back_to_is_always_settable`: time zone resolution variants
- `test_a_name_that_only_resolves_after_stripping_is_refused`: time zone resolution variants
- `test_a_real_iana_zone_is_accepted_where_the_host_can_resolve_it`: time zone resolution variants
- `test_with_no_tz_database_only_the_fallback_zone_is_accepted`: time zone resolution variants
- `test_falling_back_to_the_default_zone_is_reported_once_per_bad_name`: time zone resolution variants
- `test_the_default_zone_never_warns_even_where_zoneinfo_cannot_build_it`: time zone resolution variants
- `test_the_zone_already_stored_can_still_be_saved`: time zone resolution variants

`test_blank_names_derived_api.py`

- `test_a_typed_artisan_name_is_kept_when_the_craft_name_is_blank`: name derivation variants
- `test_a_missing_place_comes_from_the_artisan_location_when_the_artisan_has_none`: name derivation variants
- `test_clearing_remarks_on_patch_still_clears_them`: remark clear, covered by test_request_validation_errors

`test_custom_sections.py`

- `test_every_stage_can_carry_a_custom_section_including_the_eight_with_no_singleton`: registry meta checks
- `test_the_registry_dump_says_nothing_about_custom_sections`: registry meta checks
- `test_the_digest_moves_when_a_question_is_reworded`: digest details
- `test_the_digest_moves_when_an_option_is_added_and_when_one_is_relabelled`: digest details
- `test_the_digest_moves_when_a_section_is_retitled_or_reordered`: digest details
- `test_a_workshop_with_no_definition_has_an_empty_version_rather_than_a_digest_of_nothing`: digest details
- `test_help_text_is_the_one_visible_string_outside_the_digest`: digest details
- `test_a_sound_definition_has_no_problems`: definition validation variants
- `test_a_label_that_collides_with_a_singleton_label_of_that_stage_is_refused`: definition validation variants
- `test_the_same_label_on_two_different_stages_is_fine`: definition validation variants
- `test_v1_is_exactly_the_twelve_types_the_plan_names`: definition validation variants
- `test_every_problem_is_a_sentence_and_not_a_code`: definition validation variants
- `test_an_unknown_custom_key_is_dropped_and_reported_and_never_a_refusal`: coercion and protocol details
- `test_the_protocol_keys_are_not_reported_as_dropped`: coercion and protocol details
- `test_a_custom_money_is_coerced_by_exactly_the_code_a_core_money_is`: coercion and protocol details
- `test_an_option_a_designers_own_list_does_not_carry_is_named`: coercion and protocol details
- `test_required_is_enforced_only_under_submit`: coercion and protocol details
- `test_an_empty_container_is_a_designer_clearing_every_answer_and_is_written`: coercion and protocol details
- `test_the_coercion_message_wins_over_the_required_one`: coercion and protocol details
- `test_the_write_path_never_reports_a_custom_key_as_registry_drift`: scoring details
- `test_a_required_custom_field_counts_towards_the_stage_percentage`: scoring details
- `test_the_container_is_never_tested_as_a_whole`: scoring details
- `test_a_retired_field_is_skipped_exactly_as_a_deprecated_registry_field_is`: scoring details
- `test_a_custom_field_is_filed_under_its_bare_label_like_a_singleton_field`: scoring details
- `test_the_scorer_and_the_submit_gate_agree_on_every_input`: scoring details
- `test_an_unanswered_field_is_edited_in_place_and_deleted_outright`: scoring details
- `test_everything_except_the_label_may_change_on_an_answered_field`: edit variants
- `test_a_section_nobody_answered_is_removed_outright`: edit variants
- `test_a_key_retired_as_collateral_cannot_be_claimed_by_a_new_section_either`: edit variants
- `test_a_key_the_same_put_deletes_outright_is_still_free_for_the_taking`: edit variants
- `test_a_minted_key_the_supersede_walk_keeps_cannot_be_claimed_either`: edit variants
- `test_re_adding_a_section_that_was_retired_asks_it_again_rather_than_doing_nothing`: edit variants
- `test_answered_is_the_completeness_scorers_own_question`: edit variants
- `test_a_workshop_with_no_custom_sections_gets_the_identical_template_object`: document placement and formatting
- `test_a_custom_section_prints_immediately_after_the_stage_it_was_asked_at`: document placement and formatting
- `test_two_sections_on_one_stage_print_in_the_designers_own_order`: document placement and formatting
- `test_a_section_whose_stage_the_template_never_prints_becomes_its_own_annexure`: document placement and formatting
- `test_a_section_on_an_excluded_stage_is_not_orphaned_mid_narrative`: document placement and formatting
- `test_a_custom_section_template_entry_must_name_exactly_one_section`: document placement and formatting
- `test_an_unanswered_required_field_prints_the_gap_and_an_optional_one_prints_nothing`: document placement and formatting
- `test_a_section_nobody_has_reached_prints_nothing_at_all`: document placement and formatting
- `test_a_choice_prints_the_designers_own_label_and_never_the_token`: document placement and formatting
- `test_the_annexure_and_the_readiness_screen_count_one_stage_the_same_way`: document placement and formatting
- `test_a_retired_section_answered_zero_still_reaches_the_document`: document placement and formatting
- `test_the_warning_names_only_the_sections_the_document_really_leaves_out`: document placement and formatting
- `test_a_workshop_with_no_custom_sections_builds_the_document_it_always_did`: document placement and formatting
- `test_money_and_dates_print_exactly_as_the_registry_prints_them`: document placement and formatting

`test_custom_sections_endpoints.py`

- `test_this_module_covers_every_field_type_v1_allows`: endpoint variants
- `test_an_edit_rewrites_the_row_in_place_and_bounds_can_be_cleared`: endpoint variants
- `test_an_option_list_that_is_no_longer_offered_is_cleared_from_the_row`: endpoint variants
- `test_the_get_returns_retired_rows_because_a_report_has_to_print_them`: endpoint variants
- `test_a_section_is_created_edited_and_retired_through_the_same_whole_set_put`: endpoint variants
- `test_the_current_digest_is_accepted_and_a_client_that_sends_none_keeps_the_old_behaviour`: endpoint variants

`test_derived_fields.py`

- `test_every_declared_derivation_names_fields_that_exist`: derivation arithmetic and registry meta checks
- `test_the_workshop_duration_counts_both_end_days`: derivation arithmetic and registry meta checks
- `test_an_uncomputable_duration_is_absent_rather_than_zero`: derivation arithmetic and registry meta checks
- `test_a_money_product_keeps_the_fixed_two_string`: derivation arithmetic and registry meta checks
- `test_the_registry_tells_the_clients_how_to_compute`: derivation arithmetic and registry meta checks
- `test_no_required_field_tells_the_designer_to_leave_it_blank`: derivation arithmetic and registry meta checks
- `test_a_field_whose_help_declares_a_derivation_declares_one`: derivation arithmetic and registry meta checks
- `test_a_cost_line_amount_is_quantity_times_rate`: derivation arithmetic and registry meta checks
- `test_a_labour_line_amount_multiplies_all_three_factors`: derivation arithmetic and registry meta checks
- `test_a_cost_sheet_total_adds_the_heads_that_were_filled_in`: derivation arithmetic and registry meta checks
- `test_a_cost_sheet_with_no_costs_at_all_has_no_total`: derivation arithmetic and registry meta checks

`test_design_ratings.py`

- `test_the_pool_opens_only_on_a_non_empty_date`: round access variants
- `test_a_sketch_is_gated_by_its_own_date_exactly_as_a_prototype_is`: round access variants
- `test_the_pool_list_hides_unopened_pieces_from_a_stranger_and_not_from_the_room`: round access variants
- `test_a_workshop_peer_rates_and_sees_the_score_but_not_the_scorers`: round access variants
- `test_the_author_of_a_sketch_sees_its_ledger_even_after_losing_the_workshop`: round access variants
- `test_the_workshop_creator_reads_the_ledger_of_the_rows_inside_it`: round access variants
- `test_running_a_workshop_is_not_authorship_and_does_not_cost_the_creator_their_vote`: round access variants
- `test_is_row_author_reads_the_row_alone_and_never_the_workshop`: round access variants
- `test_a_null_author_is_nobodys_own_record`: round access variants
- `test_an_unrelated_designer_reaches_a_finished_pieces_pool_round_and_nothing_else`: round access variants
- `test_one_finished_prototype_does_not_open_its_unfinished_neighbours`: round access variants
- `test_an_admin_sees_the_names_in_both_rounds_whatever_the_switch_says`: round access variants
- `test_the_owner_switch_decides_only_the_pool_round_for_the_records_own_author`: round access variants
- `test_both_clocks_travel_on_every_row`: ledger write variants
- `test_a_first_rating_is_a_create_that_carries_the_denormalised_columns`: ledger write variants
- `test_a_redelivery_is_a_replay_even_though_the_ledger_truncated_the_clock_it_stored`: ledger write variants
- `test_an_amendment_a_millisecond_later_is_still_an_amendment`: ledger write variants
- `test_a_newer_device_clock_is_a_genuine_amendment`: ledger write variants
- `test_a_rating_typed_against_the_server_is_always_applied`: ledger write variants
- `test_an_amendment_with_no_device_clock_leaves_the_stored_one_alone`: ledger write variants
- `test_a_clockless_amendment_does_not_disarm_the_tunnel_rule_for_the_next_delivery`: ledger write variants
- `test_a_clock_inside_the_tolerated_skew_is_kept_verbatim`: clock tolerance variants
- `test_a_naive_device_clock_is_read_as_utc_rather_than_crashing`: clock tolerance variants
- `test_the_default_order_is_by_score_and_the_placed_order_is_the_designers`: ranking display
- `test_the_average_is_the_plain_mean_of_the_rows_given`: ranking display
- `test_an_unrated_prototype_is_ranked_last_and_not_dropped`: ranking display
- `test_ties_are_broken_deterministically_and_not_by_scan_order`: ranking display
- `test_a_rating_of_another_subject_never_contributes_to_this_ones_score`: ranking display
- `test_the_raw_ordinal_travels_only_to_the_people_who_see_the_whole_collection`: ranking display
- `test_both_routes_round_the_average_through_the_same_helper`: ranking display

`test_design_ratings_api.py`

- `test_the_registry_still_declares_what_this_api_assumes_about_it`: registry meta check
- `test_the_workshop_creator_may_rate_a_piece_they_did_not_draw`: allowed paths
- `test_a_granted_peer_reaches_their_workshops_peer_round`: allowed paths
- `test_an_unrelated_designer_reaches_an_OPENED_prototypes_pool_round`: allowed paths
- `test_a_finished_sketch_opens_to_the_pool_exactly_as_a_prototype_does`: allowed paths
- `test_a_pool_ranking_shows_a_stranger_the_opened_piece_only`: allowed paths
- `test_an_admin_reaches_every_round_of_every_piece`: allowed paths
- `test_the_records_author_reads_the_whole_ledger_and_an_admin_sees_the_names`: allowed paths
- `test_the_ranked_list_carries_both_orders`: allowed paths
- `test_a_peer_and_a_pool_rating_of_one_prototype_are_two_separate_judgements`: allowed paths
- `test_a_pool_ranking_with_nothing_opened_is_the_same_404_as_a_missing_workshop`: 404 and 422 details
- `test_an_unknown_round_is_a_422_and_names_the_two_that_exist`: 404 and 422 details
- `test_a_child_row_of_a_prototype_is_not_a_thing_that_gets_ranked`: 404 and 422 details

`test_location_stated_address.py`

- `test_a_complete_create_passes`: allowed paths
- `test_the_pincode_is_still_not_demanded`: allowed paths
- `test_an_update_may_omit_the_stated_address_for_ever`: allowed paths
- `test_an_update_that_mentions_no_location_at_all_is_fine`: allowed paths
- `test_a_geocoder_spelling_of_the_district_resolves`: resolution variants
- `test_a_state_alias_still_scopes_its_district`: resolution variants
- `test_the_subject_pin_is_a_pair_or_nothing`: resolution variants
- `test_the_subject_pin_and_the_fix_can_be_1500_km_apart`: resolution variants

`test_review_note_triggers.py`

- `test_filing_a_suggestion_notifies_the_designers_after_the_row_is_written`: notification timing
- `test_sending_back_notifies_the_designers_once_the_transaction_has_committed`: notification timing

`test_review_queue_truncation.py`

- `test_a_queue_inside_the_cap_is_not_reported_as_cut_and_pays_for_no_count`: shape and ordering variants
- `test_only_the_record_type_that_overflowed_is_counted`: shape and ordering variants
- `test_a_reviewer_with_nobody_beneath_them_gets_the_same_shape`: shape and ordering variants
- `test_without_a_page_size_the_answer_is_the_old_capped_shape`: shape and ordering variants
- `test_a_page_is_newest_first_across_record_types`: shape and ordering variants

`test_review_rating_ledger.py`

- `test_the_registry_is_still_sound`: registry and schema meta checks
- `test_both_review_entities_can_say_which_round_they_belong_to`: registry and schema meta checks
- `test_the_review_round_key_is_descriptive_and_the_ledger_is_authoritative`: registry and schema meta checks
- `test_a_deliberate_order_is_distinguishable_from_a_default_one`: registry and schema meta checks
- `test_the_pool_round_opens_on_both_rateable_entities_and_identically`: registry and schema meta checks
- `test_a_retired_field_leaves_the_wire_and_the_live_ones_arrive_on_it`: registry and schema meta checks
- `test_nothing_was_inserted_ahead_of_an_existing_field`: registry and schema meta checks
- `test_the_round_vocabulary_is_the_same_in_every_language_that_declares_it`: registry and schema meta checks
- `test_the_service_and_the_schema_agree_about_what_is_rateable`: registry and schema meta checks
- `test_the_ledger_carries_every_column_the_service_says_it_depends_on`: registry and schema meta checks
- `test_both_clocks_are_kept_because_they_answer_different_questions`: registry and schema meta checks
- `test_widening_the_device_clock_is_not_the_fix_for_the_replay_rule`: registry and schema meta checks
- `test_no_index_is_declared_that_nothing_probes`: registry and schema meta checks
- `test_the_round_listing_index_is_the_query_the_service_actually_issues`: registry and schema meta checks
- `test_the_ledger_is_not_a_fourth_write_only_table`: registry and schema meta checks

`test_stage_schema.py`

- `test_all_twenty_two_stages_are_present_and_numbered_once`: registry structure checks
- `test_every_stage_has_at_least_one_entity`: registry structure checks
- `test_no_stage_declares_two_singletons`: registry structure checks
- `test_every_enum_field_names_a_canonical_list`: registry structure checks
- `test_the_two_promoted_tool_boxes_are_record_backed_and_cannot_brick_a_stage`: registry structure checks
- `test_every_caption_points_at_a_media_field_in_its_own_entity`: registry structure checks
- `test_table_column_width_hints_are_sane`: registry structure checks
- `test_promoted_columns_all_resolve_and_target_distinct_columns`: registry structure checks
- `test_promoted_values_is_scoped_to_its_entity`: registry structure checks
- `test_registry_version_is_stable_and_content_addressed`: version and serialisation details
- `test_the_version_changes_when_a_derivation_changes`: version and serialisation details
- `test_the_version_changes_when_a_hydration_mapping_changes`: version and serialisation details
- `test_registry_serialises_and_omits_defaults`: version and serialisation details
- `test_enum_label_falls_back_rather_than_raising`: version and serialisation details
- `test_the_core_chain_is_traversable`: version and serialisation details
- `test_stage_one_drives_the_report_cover`: version and serialisation details
- `test_no_client_facing_registry_string_carries_build_time_commentary`: prose and commentary checks
- `test_no_prose_outside_the_registry_carries_build_time_commentary_either`: prose and commentary checks
- `test_no_registry_prose_shows_a_designer_the_source_it_was_written_from`: prose and commentary checks
- `test_a_stage_note_is_either_absent_or_has_something_in_it`: prose and commentary checks
- `test_the_reviewers_marginal_comments_are_kept_in_the_code_and_never_serialised`: prose and commentary checks
- `test_prose_edits_do_not_move_the_registry_version`: prose and commentary checks
- `test_a_real_number_still_passes_after_the_finiteness_guard`: coercion and bound variants
- `test_blank_is_accepted_and_becomes_none`: coercion and bound variants
- `test_bool_accepts_what_three_clients_actually_send`: coercion and bound variants
- `test_bool_rejects_a_word_it_cannot_read`: coercion and bound variants
- `test_a_record_backed_multi_enum_keeps_both_shapes_its_column_holds`: coercion and bound variants
- `test_a_declared_bound_on_a_multi_field_is_no_longer_a_silent_no_op`: coercion and bound variants
- `test_max_items_crosses_the_wire_only_once_a_field_declares_one`: coercion and bound variants
- `test_exactly_three_fields_in_the_whole_registry_declare_a_cap`: coercion and bound variants
- `test_exactly_two_fields_in_the_whole_registry_declare_a_floor`: coercion and bound variants
- `test_a_short_gallery_still_saves`: coercion and bound variants
- `test_a_gallery_one_short_leaves_the_stage_incomplete`: coercion and bound variants
- `test_a_floor_is_refused_where_it_could_never_be_satisfied`: coercion and bound variants
- `test_the_version_moves_for_a_floor_and_not_for_a_ceiling`: coercion and bound variants
- `test_the_motif_help_names_the_faults_that_are_measured_and_the_ones_that_are_not`: coercion and bound variants
- `test_the_photos_helper_puts_its_help_on_the_gallery_and_never_on_the_caption`: coercion and bound variants
- `test_time_is_normalised_to_two_digits`: normalisation variants
- `test_geo_accuracy_is_bounded_like_the_coordinates_beside_it`: normalisation variants
- `test_a_plausible_geo_accuracy_is_still_accepted`: normalisation variants
- `test_ordinary_text_survives_the_normalisation_unchanged`: normalisation variants
- `test_int_accepts_grouped_digits`: normalisation variants
- `test_a_stage_with_no_required_fields_reads_as_complete`: completeness scoring details
- `test_completeness_counts_collection_rows`: completeness scoring details
- `test_empty_collection_contributes_nothing`: completeness scoring details
- `test_missing_labels_are_deduplicated`: completeness scoring details
- `test_whitespace_only_does_not_count_as_filled`: completeness scoring details
- `test_a_stated_count_that_overrides_the_record_must_say_why`: completeness scoring details
- `test_the_reason_is_not_demanded_when_no_count_was_overridden`: completeness scoring details
- `test_the_mask_predicate_refuses_what_is_masked_aadhaar_accepts`: format declaration meta checks
- `test_a_multi_enum_must_draw_its_options_from_exactly_one_place`: format declaration meta checks
- `test_a_format_may_only_be_declared_on_a_type_that_reaches_the_branch_enforcing_it`: format declaration meta checks
- `test_the_version_changes_when_a_field_gains_a_format`: format declaration meta checks
- `test_a_legacy_bare_ten_digit_phone_is_not_refused_on_re_save`: format declaration meta checks
- `test_every_email_and_phone_field_in_the_registry_declares_a_format`: format declaration meta checks
- `test_every_declared_format_is_published_to_the_clients`: format declaration meta checks
- `test_the_pehchan_predicate_accepts_a_mask_which_is_why_no_field_declares_it`: format declaration meta checks
- `test_the_stage_three_designer_boxes_declare_the_shapes_they_were_given`: format declaration meta checks
- `test_a_pin_code_box_anywhere_in_the_registry_declares_the_pincode_format`: format declaration meta checks

`test_stage_search_text.py`

- `test_a_saved_stage_row_carries_the_words_the_designer_typed`: display and backfill details
- `test_a_hit_on_a_stage_answer_NAMES_the_stage`: display and backfill details
- `test_a_workshop_matched_on_its_own_columns_names_no_stage`: display and backfill details
- `test_the_scope_sentence_no_longer_claims_the_stages_are_unsearched`: display and backfill details
- `test_the_backfill_computes_exactly_what_the_writer_wrote`: display and backfill details

`test_stage_sync.py`

- `test_an_already_deleted_row_is_not_reported_as_removed_again`: sync variants
- `test_two_workshops_may_use_the_same_client_key`: sync variants
- `test_many_rows_without_a_client_key_coexist`: sync variants
- `test_a_soft_deleted_workshop_keeps_its_stage_data`: sync variants
- `test_an_emptied_entity_is_ignored_when_nothing_is_being_replaced`: sync variants
- `test_a_workshop_titled_in_a_non_latin_script_can_still_be_exported`: export variants
- `test_a_failed_export_records_no_phantom_row`: export variants
- `test_the_response_counts_refused_answers_and_not_the_rows_they_sat_in`: response and message details
- `test_a_draft_still_advances_on_its_first_save`: response and message details
- `test_the_submit_message_names_the_kind_of_fault_it_found`: response and message details
- `test_the_save_response_carries_no_stored_echo_block`: response and message details
- `test_the_create_forms_craft_is_backed_by_a_stage_entry`: response and message details
- `test_a_designer_editing_a_deleted_workshop_is_told_it_is_deleted`: response and message details
- `test_the_reserved_key_differs_per_stage_because_custom_reuses_one_entity_key`: reserved key and gallery variants
- `test_a_singleton_row_carries_the_reserved_client_key`: reserved key and gallery variants
- `test_the_prefill_seeded_singleton_carries_the_reserved_key_too`: reserved key and gallery variants
- `test_a_singleton_written_before_the_reserved_key_adopts_it_on_the_next_save`: reserved key and gallery variants
- `test_a_gallery_below_its_floor_saves_and_is_reported_incomplete`: reserved key and gallery variants

`test_stage_version_guard.py`

- `test_a_row_nobody_contested_is_carried_across_untouched`: guard internals and allowed variants
- `test_a_winner_that_stored_the_same_answers_is_not_a_conflict`: guard internals and allowed variants
- `test_the_settler_re_reads_rather_than_trusting_the_plan`: guard internals and allowed variants
- `test_the_refusal_sentence_is_one_line_and_names_the_next_move`: guard internals and allowed variants
- `test_a_refused_row_takes_its_promoted_columns_out_of_the_header_with_it`: guard internals and allowed variants
- `test_a_surviving_sibling_still_promotes_when_another_row_is_refused`: guard internals and allowed variants
- `test_a_create_promotes_through_its_registered_plan`: guard internals and allowed variants
- `test_a_create_with_no_plan_promotes_nothing_and_blanks_nothing`: guard internals and allowed variants
- `test_every_row_update_declares_whether_it_changed`: guard internals and allowed variants
- `test_one_changed_row_among_many_unchanged_resubmits`: guard internals and allowed variants
- `test_a_new_row_and_a_removed_row_each_resubmit`: guard internals and allowed variants
- `test_a_re_planned_row_keeps_its_own_verdict_across_the_settling`: guard internals and allowed variants
- `test_the_retry_bound_is_small_and_finite`: guard internals and allowed variants
- `test_an_ordinary_save_moves_the_counter`: guard internals and allowed variants
- `test_a_competing_write_of_the_same_answers_is_not_reported_as_a_conflict`: guard internals and allowed variants

`test_task_batch_round_trips.py`

- `test_the_round_trip_count_does_not_grow_with_the_cohort`: round-trip counts, performance
- `test_a_full_scope_costs_six_and_echoes_rows_resolve_scope_had_already_loaded`: round-trip counts, performance
- `test_the_rows_come_back_in_the_order_the_admin_typed_them`: ordering and response keys
- `test_the_response_still_carries_every_key_it_did_with_derivation_on`: ordering and response keys

`test_task_option_pickers.py`

- `test_a_colleague_past_the_cap_can_be_reached_by_name`: picker search and truncation details
- `test_the_search_narrows_the_artisan_and_workshop_pickers_too`: picker search and truncation details
- `test_the_workshop_search_also_matches_the_place`: picker search and truncation details
- `test_a_cut_artisan_list_says_it_was_cut`: picker search and truncation details
- `test_a_list_exactly_the_size_of_the_cap_is_not_called_truncated`: picker search and truncation details
- `test_a_cut_workshop_list_says_it_was_cut`: picker search and truncation details
- `test_a_higher_ranked_account_no_longer_eats_a_slot`: picker search and truncation details
- `test_which_of_three_identically_named_accounts_survives_the_cut_is_not_a_coin_toss`: picker search and truncation details

`test_workshop_access_rerequest.py`

- `test_the_admin_grant_history_is_still_cleared`: history display
- `test_the_pair_of_dates_reads_as_denied_then_asked_again`: history display

`test_workshop_access_scope.py`

- `test_a_view_only_grant_on_an_UNCURATED_workshop_is_still_reachable`: allowed and composition variants
- `test_a_level_above_the_minimum_satisfies_it`: allowed and composition variants
- `test_a_caller_that_needs_edit_says_so_and_gets_the_narrower_set`: allowed and composition variants
- `test_an_admin_is_not_narrowed_by_a_level_either`: allowed and composition variants
- `test_a_workshop_with_no_assignment_rows_at_all_is_never_excluded`: allowed and composition variants
- `test_the_four_shapes_of_row_that_do_not_curate_a_workshop_leave_it_open`: allowed and composition variants
- `test_an_admin_is_never_narrowed`: allowed and composition variants
- `test_only_granted_rows_are_fetched`: allowed and composition variants
- `test_nothing_to_exclude_composes_as_no_clause_at_all`: allowed and composition variants

`test_workshop_code_check_port.py`

- `test_the_check_is_four_crockford_characters_for_anything_it_is_handed`: format detail

`test_workshop_copy.py`

- `test_only_the_four_narrative_stages_are_copyable`: copy offer details
- `test_a_hydrated_box_is_never_offered_for_copying`: copy offer details
- `test_marking_and_confirming_a_copy`: copy offer details
- `test_a_kept_copy_is_not_re_marked_by_a_repeated_claim`: copy offer details
- `test_confirm_copied_carries_the_in_flight_frozen_guard`: copy offer details
- `test_a_non_copyable_stage_is_scored_as_it_always_was`: copy offer details
- `test_the_designers_own_text_is_offered_and_others_only_as_reference`: copy offer details
- `test_keep_as_is_makes_the_copy_count`: copy offer details
- `test_a_resent_mark_does_not_undo_keep_as_is`: copy offer details

`test_workshop_creation_rights.py`

- `test_the_refusal_a_designer_reads_is_a_sentence_and_names_the_next_move`: allowed paths, wording and gate comparisons
- `test_the_three_tiers_this_change_actually_took_it_from`: allowed paths, wording and gate comparisons
- `test_a_ministry_admin_opens_a_workshop`: allowed paths, wording and gate comparisons
- `test_an_admin_opens_a_workshop`: allowed paths, wording and gate comparisons
- `test_the_design_workshop_refusal_is_a_sentence_too`: allowed paths, wording and gate comparisons
- `test_an_admin_opens_a_design_workshop`: allowed paths, wording and gate comparisons
- `test_a_ministry_admin_opens_a_design_workshop_since_the_content_admin_ruling`: allowed paths, wording and gate comparisons
- `test_correcting_a_workshop_is_still_the_professor_floor`: allowed paths, wording and gate comparisons
- `test_the_two_gates_are_different_functions_and_that_is_the_point`: allowed paths, wording and gate comparisons
- `test_the_handset_says_exactly_what_the_server_says`: source-text checks of the clients
- `test_the_handset_asks_the_create_question_and_not_the_manage_one`: source-text checks of the clients
- `test_the_web_list_page_drops_the_create_form_and_names_the_ministry`: source-text checks of the clients
- `test_the_design_workshop_page_still_refuses_in_words`: source-text checks of the clients

`test_workshop_designer_naming.py`

- `test_naming_nobody_still_copies_the_creators_profile_byte_for_byte`: seeding and body variants
- `test_the_create_forms_own_answers_are_still_seeded_for_a_named_designer`: seeding and body variants
- `test_stage_3s_nineteen_boxes_are_the_designers_too`: seeding and body variants
- `test_the_seeding_path_never_reads_the_viewer_TABLE_so_it_cannot_guess`: seeding and body variants
- `test_the_creator_is_not_given_a_viewer_row_when_they_name_themselves`: seeding and body variants
- `test_eligibility_is_the_viewers_screens_own_rule_asked_about_that_one_account`: seeding and body variants
- `test_a_whole_ticked_TEAM_is_asked_about_in_ONE_call_and_never_id_by_id`: seeding and body variants
- `test_naming_nobody_costs_no_eligibility_QUERY_at_all`: seeding and body variants
- `test_designerUserId_is_optional_so_no_existing_client_is_broken_by_it`: seeding and body variants
- `test_the_lead_is_the_singular_field_when_a_body_sends_both`: seeding and body variants
- `test_a_body_that_ticks_names_but_names_no_lead_promotes_the_FIRST_TICKED`: seeding and body variants
- `test_a_lead_who_is_not_in_the_ticked_list_is_granted_anyway`: seeding and body variants
- `test_blanks_duplicates_and_None_all_mean_nobody_named`: seeding and body variants
- `test_the_old_singular_wire_still_produces_exactly_what_it_used_to`: seeding and body variants
- `test_designerUserIds_is_optional_and_bounded_by_the_viewers_screens_own_cap`: seeding and body variants
- `test_every_named_designer_gets_a_row_and_the_creator_gets_none`: seeding and body variants
- `test_a_TEAM_of_designers_still_seeds_exactly_ONE_designer_block`: seeding and body variants

`test_workshop_inference.py`

- `test_a_workshop_with_only_the_legacy_date_covers_that_whole_day`: window, ladder and preview details
- `test_startdate_is_preferred_over_the_legacy_date`: window, ladder and preview details
- `test_an_end_date_at_midnight_still_covers_its_whole_day`: window, ladder and preview details
- `test_a_single_day_workshop_has_a_window_at_all`: window, ladder and preview details
- `test_the_last_millisecond_end_the_web_form_sends_does_not_leak_into_the_next_day`: window, ladder and preview details
- `test_an_end_before_the_start_is_read_as_a_single_day_not_reversed`: window, ladder and preview details
- `test_a_naive_stamp_does_not_raise_when_compared_with_an_aware_window`: window, ladder and preview details
- `test_windows_containing_reports_every_overlapping_workshop`: window, ladder and preview details
- `test_the_first_rung_with_evidence_decides`: window, ladder and preview details
- `test_a_rung_with_no_evidence_falls_through_to_the_next`: window, ladder and preview details
- `test_repeated_evidence_for_one_workshop_is_not_ambiguous`: window, ladder and preview details
- `test_distinct_drops_blanks_and_keeps_first_seen_order`: window, ladder and preview details
- `test_recordedat_beats_createdat_because_it_is_when_the_work_happened`: window, ladder and preview details
- `test_a_missing_stamp_falls_through_to_the_next_column`: window, ladder and preview details
- `test_title_falls_back_rather_than_rendering_an_empty_row`: window, ladder and preview details
- `test_the_live_interviews_resolve_by_artisan_consensus`: window, ladder and preview details
- `test_the_one_artisan_less_interview_resolves_by_its_date`: window, ladder and preview details
- `test_the_preview_says_nothing_was_held_back_because_nothing_was_asked`: window, ladder and preview details

`test_workshop_join_sync.py`

- `test_a_filed_artisan_is_in_the_workshop_by_both_readings`: variants of the kept rules
- `test_a_filed_craft_is_in_the_workshop_by_both_readings`: variants of the kept rules
- `test_an_unlink_leaves_another_crafts_join_row_alone`: variants of the kept rules
- `test_an_edit_that_never_mentions_the_crafts_workshop_keeps_the_link`: variants of the kept rules

`test_workshop_scope.py`

- `test_both_spellings_clients_build_are_accepted`: clause building details
- `test_ids_are_deduplicated_in_first_seen_order`: clause building details
- `test_the_unassigned_sentinel_is_split_out_rather_than_treated_as_an_id`: clause building details
- `test_a_foreign_key_table_filters_on_workshop_id`: clause building details
- `test_the_workshop_table_filters_on_its_own_primary_key`: clause building details
- `test_unassigned_widens_a_foreign_key_table_and_empties_the_workshop_table`: clause building details
- `test_a_single_branch_is_written_flat_rather_than_as_a_one_armed_or`: clause building details
- `test_no_workshop_scope_leaves_every_bucket_untouched`: clause building details
- `test_the_scope_reaches_every_bucket_with_the_right_column`: clause building details
- `test_the_artisans_bucket_gets_all_three_readings_not_just_the_column`: clause building details
- `test_the_dispatcher_gives_each_table_its_own_reading`: clause building details
- `test_the_scope_composes_with_the_workshop_date_range`: clause building details
- `test_the_scope_composes_with_every_other_filter_at_once`: clause building details

`test_workshop_trash_listing.py`

- `test_both_admin_tiers_reach_the_trash`: trash listing details
- `test_a_designers_ordinary_list_is_untouched_by_the_new_parameters`: trash listing details
- `test_deleted_only_asks_for_the_deleted_rows_and_nothing_else`: trash listing details
- `test_include_deleted_drops_the_filter_rather_than_inverting_it`: trash listing details
- `test_deleted_only_wins_when_a_caller_sends_both`: trash listing details
- `test_the_trash_is_ordered_by_when_each_row_went`: trash listing details
- `test_the_other_filters_still_compose_with_the_trash`: trash listing details
- `test_the_trash_names_who_deleted_each_row_in_one_query`: trash listing details
- `test_a_deleter_whose_account_is_gone_keeps_the_id_and_gets_no_name`: trash listing details
- `test_a_row_deleted_by_nobody_costs_no_account_query`: trash listing details
- `test_the_ordinary_list_carries_no_deletion_pointer_at_all`: trash listing details
- `test_the_total_counts_the_whole_trash_and_not_the_page`: trash listing details
- `test_an_empty_trash_is_a_zero_and_not_an_absence`: trash listing details

`test_workshop_types.py`

- `test_the_six_registry_tokens_all_have_a_type_row`: seed, read and reorder details
- `test_exactly_the_design_prototype_type_routes_at_the_design_workshop_table`: seed, read and reorder details
- `test_the_seeded_labels_are_the_registry_s_own_words`: seed, read and reorder details
- `test_every_signed_in_account_may_READ_the_list`: seed, read and reorder details
- `test_editing_a_label_is_safe_and_never_touches_the_key`: seed, read and reorder details
- `test_a_retired_type_leaves_the_picker_and_stays_on_the_admin_screen`: seed, read and reorder details
- `test_a_type_nothing_uses_is_deleted_outright`: seed, read and reorder details
- `test_reorder_moves_the_whole_list_in_one_request`: seed, read and reorder details
- `test_reorder_refuses_an_id_this_server_does_not_have`: seed, read and reorder details
- `test_the_reorder_path_is_not_swallowed_by_the_id_route`: seed, read and reorder details

`test_workshops.py`

- `test_truncated_is_false_when_the_repository_holds_exactly_the_cap`: boundary variants
- `test_an_empty_repository_is_not_truncated`: boundary variants

### Parametrize lists cut down

- `test_batch_timezone.py::test_a_string_the_queue_cannot_use_is_refused`: 6 to 3 cases
- `test_custom_sections.py::test_media_rich_text_references_and_coordinates_are_refused_in_v1`: 8 to 3 cases
- `test_design_ratings.py::test_a_score_outside_the_scale_is_refused`: 5 to 3 cases
- `test_stage_schema.py::test_a_number_that_is_not_a_number_is_refused`: 8 to 3 cases
- `test_stage_schema.py::test_money_is_stored_as_a_two_place_string`: 4 to 3 cases

### Kept

- `test_approval_sees_layer_and_section_changes.py`: KEEP 6: failing-first proofs kept in failing_first.json; 2 of 2 tests kept
- `test_batch_timezone.py`: KEEP 3: an unusable time zone is refused and nothing is written; 2 of 9 tests kept
- `test_blank_names_derived_api.py`: KEEP 3: the shipped Android tool body saves and a nameless tool is a readable 422; KEEP 1: validation logs the path and not the value; 3 of 6 tests kept
- `test_custom_sections.py`: KEEP 2: custom sections can never reach registry entities, collections or promoted columns; KEEP 3: unsound definitions are refused; KEEP 2: custom answers save per field, survive retirement and never destroy stored answers; KEEP 2: answered fields are superseded or retired, never rewritten, and keys are never reused; KEEP 2: answers reach the document under the wording they were given; 33 of 80 tests kept
- `test_custom_sections_endpoints.py`: KEEP 6: the body that answered 500 now saves; KEEP 2: definitions are stored as sent; answered fields are superseded or retired; KEEP 3: refused definitions, stale tabs and bad digests write nothing; 7 of 13 tests kept
- `test_derived_fields.py`: KEEP 2: blank derivable fields store the computed value and typed values are never overwritten; KEEP 6: the stage that could not be submitted now can; 3 of 14 tests kept
- `test_design_ratings.py`: KEEP 1: who may rate and see names in each round; KEEP 1: designers cannot rate their own work and peers see only their own row; KEEP 2: ratings never enter stage data, replays write nothing and never undo an amendment; KEEP 3: out-of-scale, boolean, reviewerless and future-dated ratings are refused; KEEP 2: a vanished row is a refusal, not a crash; 17 of 47 tests kept
- `test_design_ratings_api.py`: KEEP 1: outsiders, anonymous callers and authors are refused at every rating door; KEEP 2: ratings round-trip, stale deliveries never undo, peers see only their own row; 13 of 26 tests kept
- `test_location_stated_address.py`: KEEP 3: creates need a state, district and location; updates may not empty a stored location; KEEP 2: districts are judged in their state and the subject pin is never derived; 6 of 14 tests kept
- `test_review_note_triggers.py`: KEEP 2: a refused send-back notifies nobody; 1 of 3 tests kept
- `test_review_queue_truncation.py`: KEEP 5: a cut queue says so, paging reaches every record, bad cursors are plain refusals; 3 of 8 tests kept
- `test_review_rating_ledger.py`: KEEP 2: the rating ledger's score range, one-per-round rule and cascades in the database; KEEP 2: a retired column's key is not reused; 5 of 20 tests kept
- `test_save_stage_resubmission.py`: KEEP 2: officers' writes never resubmit; a designer's edit does once; 4 of 4 tests kept
- `test_stage_schema.py`: KEEP 2: the registry is sound, keys are unique, only basic fields are required; KEEP 3: money, numbers, enums, lists and galleries are validated; KEEP 3: dates, coordinates, text and lengths are validated; one bad field never loses the others; KEEP 1: identity and contact fields are validated and masks are never stored as numbers; 27 of 86 tests kept
- `test_stage_search_text.py`: KEEP 1: re-saves replace the column, phone numbers never reach it, deleted rows stop matching; KEEP 5: a stage answer is findable; 4 of 9 tests kept
- `test_stage_sync.py`: KEEP 2: stage sync updates, deletes and resurrects exactly what the client named; KEEP 2: saves never destroy stored values, collide, demote or misfile rows; KEEP 3: bad filters and oversized notes are refused, never a 500; KEEP 1: strangers learn nothing about a deleted workshop; 27 of 45 tests kept
- `test_stage_version_guard.py`: KEEP 2: contested rows are refused, never overwritten or re-created, and siblings still save; KEEP 2: no-op and refused saves never resubmit; 9 of 24 tests kept
- `test_task_batch_round_trips.py`: KEEP 1: the bulk assignment check matches the per-assignee one, never self-assigns, never duplicates; 3 of 7 tests kept
- `test_task_option_pickers.py`: KEEP 1: the caller is never offered themselves; 1 of 9 tests kept
- `test_workshop_access_rerequest.py`: KEEP 1: a re-request keeps the refusal on record, is pending again and does not jump the queue; 3 of 5 tests kept
- `test_workshop_access_scope.py`: KEEP 1: curated rosters, view-only grants, pending and revoked rows never open a workshop for a save; KEEP 1: the clause excludes by id; 5 of 14 tests kept
- `test_workshop_code_check_port.py`: KEEP 3: the code check matches the browser's shared vectors; 1 of 2 tests kept
- `test_workshop_copy.py`: KEEP 2: unconfirmed copies never count, frozen reports refuse, outsiders are offered nothing; 4 of 13 tests kept
- `test_workshop_create_date.py`: KEEP 3: a create needs a date; 2 of 2 tests kept
- `test_workshop_creation_rights.py`: KEEP 1: designers and lower tiers cannot open workshops or design workshops; KEEP 1: the create gates are wired to their routes; 5 of 18 tests kept
- `test_workshop_designer_naming.py`: KEEP 2: a named designer's own profile is copied, never the admin's, and the row is authored by the admin; KEEP 2: eligibility is settled before any write and a partial grant does not pretend success; KEEP 1: the grant loop adds and never replaces; 6 of 23 tests kept
- `test_workshop_inference.py`: KEEP 2: inference never guesses: undated, ambiguous and late records stay unmapped; KEEP 1: a post holder's run reports what it left alone; 5 of 23 tests kept
- `test_workshop_join_sync.py`: KEEP 2: filing, refiling and unlinking keep the roster and join rows exact; 6 of 10 tests kept
- `test_workshop_scope.py`: KEEP 2: no scope means every workshop and an impossible scope narrows to nothing; KEEP 1: the scope composes with search rather than replacing it; 4 of 17 tests kept
- `test_workshop_trash_listing.py`: KEEP 1: only admins see deleted workshops; the default list hides them; 2 of 15 tests kept
- `test_workshop_types.py`: KEEP 1: only admins manage types; keys never change; types in use are never deleted; 8 of 18 tests kept
- `test_workshops.py`: KEEP 3: the list says when it was truncated in its envelope; 2 of 4 tests kept

## Record writes, replay, preconditions, completeness and reference carry

15 files and 373 tests before; 14 files and 95 tests after.

### Deleted files

- `test_record_save_contract.py`: every remaining check reads client or route source as text, or checks a descriptive JSON for self-consistency

### Deleted tests

`test_record_client_key_replay.py`

- `test_an_absent_key_costs_not_even_a_read`: lookup internals and allowed variants
- `test_an_unseen_key_reads_once_and_answers_none`: lookup internals and allowed variants
- `test_the_include_is_passed_through_so_the_replay_carries_the_same_relations`: lookup internals and allowed variants
- `test_only_a_clientkey_unique_violation_is_read_as_a_replay`: lookup internals and allowed variants
- `test_any_other_failure_of_the_create_is_re_raised_by_the_caller`: lookup internals and allowed variants
- `test_the_second_answer_mirrors_the_first_and_carries_no_replay_flag`: lookup internals and allowed variants
- `test_an_absent_key_leaves_the_product_route_exactly_as_it_was`: lookup internals and allowed variants
- `test_the_tool_route_answers_a_replay_with_the_stored_row`: lookup internals and allowed variants
- `test_the_four_create_schemas_accept_a_key_and_default_it_to_none`: lookup internals and allowed variants
- `test_the_key_is_never_attributed_to_the_designer_as_a_field_they_filled_in`: lookup internals and allowed variants
- `test_the_already_protected_models_did_not_grow_a_second_mechanism`: lookup internals and allowed variants

`test_record_completeness.py`

- `test_the_block_shape_is_the_contract`: block shape, rule meta checks and endpoint details
- `test_sentence_and_percent_edges`: block shape, rule meta checks and endpoint details
- `test_zero_is_present_and_unknown_is_not`: block shape, rule meta checks and endpoint details
- `test_every_required_rule_is_one_the_artisan_form_already_refuses_without`: block shape, rule meta checks and endpoint details
- `test_no_rule_names_prose_identity_contact_or_a_missing_column`: block shape, rule meta checks and endpoint details
- `test_every_count_has_a_clause_and_a_definition`: block shape, rule meta checks and endpoint details
- `test_every_committed_copy_is_the_shared_file`: block shape, rule meta checks and endpoint details
- `test_every_list_route_refuses_an_unknown_completeness`: block shape, rule meta checks and endpoint details
- `test_the_rules_endpoint_serves_the_file_with_an_etag_and_answers_304`: block shape, rule meta checks and endpoint details
- `test_the_missing_craft_start_date_is_listed_under_required`: block shape, rule meta checks and endpoint details
- `test_a_rejected_image_is_not_a_photo`: block shape, rule meta checks and endpoint details
- `test_workshop_links_count_through_either_source`: block shape, rule meta checks and endpoint details
- `test_post_and_patch_answer_with_the_block`: block shape, rule meta checks and endpoint details
- `test_a_browser_may_read_the_rules_etag`: block shape, rule meta checks and endpoint details
- `test_counts_for_is_one_query_per_source_for_a_page_of_100`: query count, performance

`test_record_filing_unchanged.py`

- `test_resending_the_workshop_a_record_is_filed_under_asks_nothing`: allowed paths and wording
- `test_the_unchanged_id_is_compared_after_trimming`: allowed paths and wording
- `test_the_loaders_other_refusals_reach_the_caller_unchanged`: allowed paths and wording
- `test_a_create_naming_a_workshop_is_still_asked`: allowed paths and wording
- `test_the_refusal_is_a_sentence_a_designer_can_act_on`: allowed paths and wording

`test_record_filters.py`

- `test_resolve_types_accepts_both_spellings_clients_use`: filter parsing variants
- `test_resolve_types_refuses_a_name_it_does_not_know`: filter parsing variants
- `test_every_bucket_is_returned_even_when_no_filter_touches_it`: filter parsing variants
- `test_reading_the_repository_is_open_to_every_rank`: filter parsing variants
- `test_a_free_text_query_is_the_only_thing_a_plain_search_adds`: filter parsing variants
- `test_the_workshop_arm_is_the_tag_pair_and_is_absent_when_there_is_nothing_to_add`: filter parsing variants
- `test_place_reaches_the_buckets_that_have_the_column_and_no_others`: filter parsing variants
- `test_filters_compose_rather_than_replace_one_another`: filter parsing variants
- `test_the_workshop_date_range_falls_back_to_the_legacy_column`: filter parsing variants
- `test_artisans_are_inside_the_date_range_too`: filter parsing variants
- `test_a_nul_byte_in_the_query_is_stripped_not_rejected`: filter parsing variants
- `test_the_field_name_travels_into_the_message`: filter parsing variants
- `test_the_list_filter_accepts_both_spellings_clients_use`: filter parsing variants
- `test_absent_empty_and_all_blank_are_all_do_not_filter`: filter parsing variants
- `test_the_field_name_travels_into_the_plural_message_too`: filter parsing variants
- `test_a_token_repeated_across_the_two_spellings_narrows_once`: filter parsing variants
- `test_surrounding_whitespace_does_not_make_a_second_token`: filter parsing variants
- `test_the_case_handling_is_resolve_types_case_handling`: filter parsing variants
- `test_the_fold_returns_the_vocabularys_spelling_and_never_the_clients`: filter parsing variants
- `test_the_plural_accepts_a_lower_case_enum_value_where_the_singular_refuses_it`: filter parsing variants
- `test_a_vocabulary_that_folds_onto_itself_is_a_server_error_not_a_silent_winner`: filter parsing variants
- `test_the_backslash_is_escaped_first_or_the_escape_escapes_itself`: filter parsing variants
- `test_the_control_byte_strip_still_runs_and_composes_with_the_escape`: filter parsing variants
- `test_an_equality_filter_is_deliberately_NOT_escaped`: filter parsing variants

`test_record_number_bounds.py`

- `test_tool_refuses_a_negative_on_create_and_names_the_column`: variants of the kept rule
- `test_tool_refuses_a_negative_on_update_too`: variants of the kept rule
- `test_zero_and_omission_are_still_accepted_on_product`: variants of the kept rule
- `test_zero_and_omission_are_still_accepted_on_tool`: variants of the kept rule
- `test_a_positive_measurement_is_unchanged_by_the_bound`: variants of the kept rule

`test_record_patch_clearing.py`

- `test_the_record_patch_dumps_with_exclude_unset`: dump and declaration meta checks
- `test_the_record_routes_do_not_share_one_clearable_list`: dump and declaration meta checks
- `test_every_nullable_column_a_client_can_send_is_either_clearable_or_exempt`: dump and declaration meta checks
- `test_detaching_a_questionnaire_from_its_workshop_still_works`: dump and declaration meta checks
- `test_the_section_patch_has_no_nullable_column_to_declare`: dump and declaration meta checks
- `test_the_interview_patch_dumps_with_exclude_unset`: dump and declaration meta checks

`test_record_update_precondition.py`

- `test_all_six_update_schemas_accept_the_precondition_and_default_it_to_absent`: parsing and tolerance variants
- `test_the_precondition_parses_the_timestamp_the_api_itself_emits`: parsing and tolerance variants
- `test_the_precondition_is_popped_out_of_the_body_before_anything_reads_it`: parsing and tolerance variants
- `test_taking_an_absent_precondition_answers_none_and_leaves_the_body_alone`: parsing and tolerance variants
- `test_a_non_datetime_that_somehow_reached_the_body_is_dropped_rather_than_compared`: parsing and tolerance variants
- `test_no_precondition_passes_which_is_every_client_shipped_to_date`: parsing and tolerance variants
- `test_an_exact_match_passes`: parsing and tolerance variants
- `test_a_precision_loss_a_real_round_trip_produces_still_matches`: parsing and tolerance variants
- `test_a_naive_timestamp_is_read_as_utc_rather_than_refused`: parsing and tolerance variants
- `test_the_code_tells_this_409_apart_from_the_identity_and_name_clashes`: parsing and tolerance variants
- `test_the_tolerance_is_documented_as_a_narrowing_and_not_as_a_promise`: parsing and tolerance variants
- `test_the_interview_update_accepts_the_precondition_and_defaults_it_to_absent`: parsing and tolerance variants

`test_record_update_precondition_lock.py`

- `test_no_precondition_touches_nothing`: lock internals
- `test_a_match_claims_the_row_with_a_conditional_write`: lock internals
- `test_only_known_models_are_claimed`: lock internals

`test_record_write_path.py`

- `test_the_authoritative_workshop_stamp_in_the_payload_is_kept`: allowed variants
- `test_a_create_is_unchanged_by_the_seed`: allowed variants
- `test_a_previous_row_with_no_metadata_at_all_still_works`: allowed variants
- `test_a_nullable_scalar_named_by_the_caller_survives_the_clean`: allowed variants
- `test_the_global_set_still_applies_when_a_caller_names_its_own`: allowed variants
- `test_clearing_and_title_casing_compose`: allowed variants
- `test_the_id_tiebreaker_is_appended_in_the_direction_of_the_sort`: order helper details
- `test_a_multi_clause_order_keeps_its_clauses_and_their_order`: order helper details
- `test_an_order_that_already_names_id_is_returned_unchanged`: order helper details
- `test_the_helper_does_not_mutate_the_order_it_was_given`: order helper details
- `test_the_custom_form_answer_batch_dedupes_the_same_way`: variants of the kept rules
- `test_folding_a_create_into_an_existing_interview_keeps_its_stored_metadata`: variants of the kept rules
- `test_the_interview_patch_route_actually_declares_its_nullable_scalars`: variants of the kept rules

`test_reference_carry.py`

- `test_no_source_column_is_unaccounted_for`: ledger and registry meta checks
- `test_no_source_relation_is_unaccounted_for`: ledger and registry meta checks
- `test_no_column_is_both_carried_and_refused`: ledger and registry meta checks
- `test_the_ledger_names_real_workshop_fields`: ledger and registry meta checks
- `test_the_registry_is_sound`: ledger and registry meta checks
- `test_every_mapping_source_exists_and_every_produced_key_lands`: ledger and registry meta checks
- `test_a_field_that_promises_to_fill_itself_in_actually_does`: ledger and registry meta checks
- `test_inches_become_centimetres_and_the_factor_is_exact`: unit and enum translation details
- `test_the_source_columns_say_inches_and_the_target_fields_say_centimetres`: unit and enum translation details
- `test_the_tool_measurements_whose_unit_nobody_knows_do_not_claim_one`: unit and enum translation details
- `test_every_translation_table_names_every_member_of_its_prisma_enum`: unit and enum translation details
- `test_the_mirrored_registry_lists_match_their_prisma_enums`: unit and enum translation details
- `test_the_registry_tradition_list_is_the_tool_forms_shared_list`: unit and enum translation details
- `test_every_translated_target_can_actually_hold_what_the_table_produces`: unit and enum translation details
- `test_an_unmapped_token_is_logged_and_not_raised`: unit and enum translation details
- `test_experience_and_age_now_come_from_columns_with_the_legacy_metadata_behind_them`: interview carry details
- `test_a_fully_documented_artisan_arrives_whole`: interview carry details
- `test_a_documented_questionnaire_interview_arrives_whole`: interview carry details
- `test_an_interview_that_answered_nothing_says_zero_rather_than_nothing`: interview carry details
- `test_a_section_whose_only_row_is_blank_is_not_a_covered_section`: interview carry details
- `test_an_interview_recorded_as_section_clips_counts_its_sections`: interview carry details
- `test_an_uploaded_photograph_is_not_read_as_a_section_code`: interview carry details
- `test_a_section_tagged_on_a_media_row_counts_without_any_response`: interview carry details
- `test_a_section_the_row_cannot_resolve_leaves_the_box_blank`: interview carry details
- `test_the_last_answered_date_ignores_a_row_nobody_answered`: interview carry details
- `test_an_interview_of_nothing_but_blank_rows_prints_no_date`: interview carry details
- `test_the_review_verdict_is_live_in_the_sublabel_and_never_on_the_entry`: product and tool carry details
- `test_the_questionnaire_picker_is_scoped_by_the_account_and_not_by_the_workshop`: product and tool carry details
- `test_the_interview_picker_orders_by_title_because_nulls_sort_first_under_desc`: product and tool carry details
- `test_the_interview_model_has_no_photograph_and_cannot_be_cascaded_from`: product and tool carry details
- `test_a_fully_documented_product_arrives_whole_and_in_centimetres`: product and tool carry details
- `test_a_product_type_with_no_honest_category_leaves_the_category_blank`: product and tool carry details
- `test_an_enum_member_that_is_only_ever_a_form_default_is_not_carried_as_an_answer`: product and tool carry details
- `test_a_fully_documented_tool_arrives_whole`: product and tool carry details
- `test_the_measurement_method_crosses_with_the_number_it_qualifies`: product and tool carry details
- `test_a_record_whose_dimensions_were_all_typed_says_nothing_at_all`: product and tool carry details
- `test_the_note_never_names_a_dimension_that_has_no_number_to_qualify`: product and tool carry details
- `test_the_workshop_prints_the_record_sheets_own_two_phrases_and_not_a_third_vocabulary`: product and tool carry details
- `test_the_method_carry_covers_exactly_the_columns_a_method_can_be_stamped_on`: product and tool carry details
- `test_the_method_note_is_recomputable_by_the_divergence_path`: product and tool carry details
- `test_where_a_tool_was_obtained_is_not_guessed_from_who_made_it`: product and tool carry details
- `test_a_documented_process_reaches_the_overview_whole_including_its_sub_steps`: process and cascade details
- `test_a_step_with_two_notes_is_still_one_bullet_in_the_report`: process and cascade details
- `test_a_process_step_row_still_receives_only_the_three_it_should`: process and cascade details
- `test_exactly_three_boxes_have_two_writers`: process and cascade details
- `test_the_product_the_designer_picked_answers_documented_for`: process and cascade details
- `test_re_picking_the_process_hands_the_box_to_the_process`: process and cascade details
- `test_a_stale_pair_prints_the_processs_parent`: process and cascade details
- `test_the_half_done_cascade_clears_the_process_it_no_longer_names`: process and cascade details
- `test_the_half_done_cascade_clears_a_process_steps_required_name`: process and cascade details
- `test_unlinking_a_participant_still_keeps_the_name_it_filled_in`: process and cascade details
- `test_clearing_the_product_too_leaves_the_row_uniformly_stale`: process and cascade details
- `test_a_build_that_never_sends_the_product_cannot_trip_the_clear`: process and cascade details
- `test_the_older_artisan_cascade_gets_the_same_treatment`: process and cascade details
- `test_a_prototypes_source_product_goes_when_the_artisan_does`: process and cascade details
- `test_the_clear_runs_even_when_the_payload_resolves_no_record_at_all`: process and cascade details
- `test_an_older_client_sending_only_the_process_still_fills_the_box`: process and cascade details
- `test_a_documented_craft_reaches_the_cover_page_whole`: craft and media note details
- `test_where_a_record_was_documented_crosses_and_the_join_key_does_not`: craft and media note details
- `test_what_a_record_has_on_file_is_stated_and_never_copied`: craft and media note details
- `test_a_tools_numbered_making_sequence_is_named_and_a_grid_frame_is_not_counted`: craft and media note details
- `test_every_media_note_field_is_measured_against_its_own_subject_word`: craft and media note details
- `test_the_media_note_cannot_overrun_the_bound_its_field_declares`: craft and media note details
- `test_the_media_note_headroom_is_measured_rather_than_implied`: craft and media note details
- `test_the_process_media_note_has_its_own_bound_and_its_own_grammar`: craft and media note details
- `test_the_pin_on_the_subjects_place_now_crosses_for_all_three_models`: craft and media note details
- `test_a_field_promoted_to_rich_text_still_receives_the_records_prose`: craft and media note details
- `test_re_pointing_at_a_thinly_documented_record_clears_all_of_the_new_fields`: craft and media note details
- `test_every_carried_photograph_carries_its_caption`: craft and media note details
- `test_the_measurement_grid_shot_is_not_the_records_photograph`: craft and media note details
- `test_a_tool_picked_on_a_stage_names_every_artisan_head_first`: picker, rich text and layout details
- `test_tool_references_filter_and_search_by_every_artisan_of_the_tool`: picker, rich text and layout details
- `test_a_reviewers_verdict_is_visible_while_choosing_and_is_never_copied_onto_the_entry`: picker, rich text and layout details
- `test_no_reference_model_joins_a_relation_none_of_its_lambdas_reads`: picker, rich text and layout details
- `test_a_formatted_column_is_json_in_the_database_so_the_premise_holds`: picker, rich text and layout details
- `test_a_formatted_record_column_arrives_as_prose_and_never_as_json`: picker, rich text and layout details
- `test_an_unformatted_column_leaves_the_flattening_boundary_untouched`: picker, rich text and layout details
- `test_the_subject_pin_is_not_flattened_into_a_string`: picker, rich text and layout details
- `test_no_new_table_column_was_added_to_a_table_whose_widths_are_already_full`: picker, rich text and layout details
- `test_the_tables_whose_declared_widths_govern_still_do`: picker, rich text and layout details
- `test_the_two_surfaces_lay_out_the_same_table_the_same_way`: picker, rich text and layout details
- `test_the_hydration_table_grew_and_no_pair_was_lost`: picker, rich text and layout details
- `test_no_reference_model_asks_prisma_for_a_media_relation_its_delegate_does_not_have`: picker, rich text and layout details
- `test_no_internal_source_field_is_unaccounted_for`: internal mapping meta checks and variants
- `test_no_internal_source_field_is_both_carried_and_refused`: internal mapping meta checks and variants
- `test_the_internal_ledger_is_the_mapping_and_not_a_description_of_it`: internal mapping meta checks and variants
- `test_every_internal_ref_is_either_hydrated_or_refused_in_writing`: internal mapping meta checks and variants
- `test_a_prototype_fills_the_catalogue_row_that_names_it`: internal mapping meta checks and variants
- `test_a_prototype_edited_afterwards_does_not_rewrite_a_catalogue_row`: internal mapping meta checks and variants
- `test_re_pointing_at_another_prototype_clears_and_rewrites`: internal mapping meta checks and variants
- `test_a_prototype_addressed_by_the_key_the_handset_generated_still_resolves`: internal mapping meta checks and variants
- `test_the_validation_row_takes_the_three_measurements_and_none_of_the_verdict`: internal mapping meta checks and variants
- `test_a_carried_value_is_stamped_with_the_row_it_came_from`: internal mapping meta checks and variants
- `test_without_a_workshop_to_scope_to_the_carry_is_skipped_and_says_so`: internal mapping meta checks and variants
- `test_the_picker_sends_the_keys_the_mapping_reads_and_no_others`: internal mapping meta checks and variants
- `test_an_internal_mapping_reading_a_field_the_source_does_not_have_fails_validation`: internal mapping meta checks and variants
- `test_an_internal_mapping_reading_a_RETIRED_field_fails_validation`: internal mapping meta checks and variants
- `test_stage_one_keeps_a_craft_it_already_links_whatever_its_status`: internal mapping meta checks and variants

`test_reference_offset.py`

- `test_the_first_page_is_the_call_it_always_was`: first-page shape

`test_reference_registry.py`

- `test_a_ref_filter_by_naming_a_field_that_does_not_exist_fails_validation`: registry declaration meta checks
- `test_a_ref_filter_by_that_resolves_is_accepted`: registry declaration meta checks
- `test_a_field_cannot_narrow_itself`: registry declaration meta checks
- `test_only_a_ref_field_may_carry_a_cascade_or_a_scope`: registry declaration meta checks
- `test_an_unknown_ref_scope_fails_validation`: registry declaration meta checks
- `test_every_ref_field_publishes_a_scope_to_the_clients`: registry declaration meta checks
- `test_a_cascade_is_published_and_an_absent_one_is_not`: registry declaration meta checks
- `test_the_hydration_mapping_crosses_the_wire_with_the_field`: registry declaration meta checks
- `test_a_field_that_hydrates_nothing_publishes_nothing`: registry declaration meta checks
- `test_every_hydration_target_is_a_real_field_of_its_entity`: registry declaration meta checks
- `test_a_hydration_target_that_does_not_exist_fails_validation`: registry declaration meta checks
- `test_a_hydration_path_naming_a_non_ref_field_fails_validation`: registry declaration meta checks
- `test_the_documented_process_now_fills_more_than_its_name`: registry declaration meta checks
- `test_a_prototype_is_not_the_product_it_derives_from`: registry declaration meta checks
- `test_the_web_carries_the_same_hydration_table`: registry declaration meta checks
- `test_the_roster_picker_is_the_one_artisan_field_that_is_not_scoped`: registry declaration meta checks
- `test_the_records_the_requirement_named_are_selectable`: registry declaration meta checks
- `test_the_survey_plan_links_the_instrument_without_disturbing_the_prose_beside_it`: registry declaration meta checks
- `test_a_record_backed_multi_enum_declares_a_picker_the_wire_can_carry`: registry declaration meta checks
- `test_the_two_artisan_fed_product_pickers_cascade_from_the_artisan_on_their_own_row`: registry declaration meta checks
- `test_both_process_pickers_cascade_from_the_product_on_their_own_row`: registry declaration meta checks
- `test_the_cascade_parent_is_never_the_text_box_that_holds_the_parents_name`: registry declaration meta checks
- `test_the_text_a_reference_fills_in_is_kept_and_says_so`: registry declaration meta checks
- `test_the_core_chain_is_still_traversable`: registry declaration meta checks
- `test_the_picker_comes_before_the_fields_it_fills_in`: registry declaration meta checks

`test_reference_resolver.py`

- `test_the_workshop_scope_offers_the_artisans_in_the_room`: option listing and fill details
- `test_a_heavily_photographed_artisan_does_not_starve_the_next_one`: option listing and fill details
- `test_the_roster_picker_sees_the_whole_table`: option listing and fill details
- `test_an_unlinked_workshop_falls_back_rather_than_showing_nothing`: option listing and fill details
- `test_the_product_list_holds_only_the_chosen_artisan_s_products`: option listing and fill details
- `test_without_a_filter_the_workshop_s_whole_catalogue_is_offered`: option listing and fill details
- `test_a_roster_entry_narrows_the_products_as_an_artisan_id_would`: option listing and fill details
- `test_a_model_that_cannot_be_filtered_says_so`: option listing and fill details
- `test_the_result_is_bounded_and_says_when_it_was_cut`: option listing and fill details
- `test_search_narrows_by_name`: option listing and fill details
- `test_an_in_record_reference_is_served_from_this_workshop_s_own_rows`: option listing and fill details
- `test_choosing_an_artisan_fills_the_row_in`: option listing and fill details
- `test_picking_a_different_artisan_rewrites_the_row`: option listing and fill details
- `test_a_gallery_survives_a_re_pointed_reference`: option listing and fill details
- `test_choosing_a_product_fills_the_baseline_row_in`: option listing and fill details
- `test_a_category_that_does_not_map_is_left_for_the_designer`: option listing and fill details
- `test_a_category_that_does_map_is_carried_across`: option listing and fill details
- `test_choosing_a_documented_process_fills_the_step_in`: option listing and fill details
- `test_the_documented_process_reaches_the_printed_report`: option listing and fill details
- `test_the_craft_picker_reaches_the_promoted_column`: option listing and fill details
- `test_a_scanned_record_in_this_cluster_becomes_an_option`: scanned record details
- `test_without_the_parameter_the_answer_is_the_one_it_always_gave`: scanned record details
- `test_a_scanned_record_from_another_cluster_is_reported_and_not_hidden`: scanned record details
- `test_the_out_of_scope_row_is_not_in_the_ordinary_option_list`: scanned record details
- `test_an_id_that_names_nothing_is_not_out_of_scope`: scanned record details
- `test_the_probe_drops_the_workshop_clause_and_nothing_else`: scanned record details
- `test_a_tag_printed_before_the_row_synced_still_resolves`: scanned record details
- `test_a_tag_printed_after_the_row_synced_still_resolves`: scanned record details
- `test_a_tentative_sketch_is_promoted_above_the_rest`: tentative partition details
- `test_the_partition_is_stable_inside_each_group`: tentative partition details
- `test_the_cap_falls_after_the_partition`: tentative partition details
- `test_a_tentative_row_is_never_the_one_the_cap_cuts`: tentative partition details
- `test_the_flag_travels_and_the_stage_s_answers_do_not`: tentative partition details
- `test_the_payload_says_it_reordered_and_names_the_registry_s_word`: tentative partition details
- `test_a_value_a_designer_cannot_have_ticked_is_not_tentative`: tentative partition details
- `test_an_unanswered_box_leaves_the_sketch_exactly_where_it_was`: tentative partition details
- `test_the_search_narrows_first_and_the_partition_orders_what_survived`: tentative partition details
- `test_an_entity_without_the_flag_is_answered_exactly_as_before`: tentative partition details
- `test_an_external_reference_model_makes_no_claim_about_tentativeness`: tentative partition details
- `test_the_questionnaire_picker_carries_the_asking_account_into_the_query`: tentative partition details

### Kept

- `test_record_client_key_replay.py`: KEEP 2: a replayed create answers the stored row, never another account's, never a duplicate or a 500; KEEP 3: update schemas refuse a client key; 10 of 21 tests kept
- `test_record_completeness.py`: KEEP 3: the shared completeness vectors hold, bad modes are refused, the sibling carries the same rules; KEEP 2: the filter and Postgres agree with the meter; KEEP 1: the block carries names, never values, even for masked viewers; KEEP 1: a failing count never fails the response; the rules need sign-in; 9 of 24 tests kept
- `test_record_edit_routes_db.py`: KEEP 1: view, contribute and edit access on interview writes against a real database; 6 of 6 tests kept
- `test_record_filing_unchanged.py`: KEEP 1: moving a record to a workshop the caller is not on, or a deleted one, is refused without leaking; 3 of 8 tests kept
- `test_record_filters.py`: KEEP 1: the download predicate narrows below professor and mine means mine; KEEP 3: unknown values are a 422, never a 500; KEEP 1: no raw filter string reaches an enum column and search wildcards are escaped; 9 of 33 tests kept
- `test_record_number_bounds.py`: KEEP 3: negative measurements are refused on create and update; 2 of 7 tests kept
- `test_record_patch_clearing.py`: KEEP 2: explicit nulls clear, unsent keys are untouched, non-authors cannot clear, parents are protected; KEEP 2: entry, questionnaire and question patches clear what they are asked to and still check attachments; 9 of 15 tests kept
- `test_record_update_precondition.py`: KEEP 2: stale or unparseable preconditions are refused; rows without a stamp still save; KEEP 2: every update route checks before writing and takes the key out of the body; 6 of 18 tests kept
- `test_record_update_precondition_lock.py`: KEEP 2: two corrections against one version cannot both land; 3 of 6 tests kept
- `test_record_write_path.py`: KEEP 2: patches keep metadata, server stamps are not resurrected, clients cannot write provenance; KEEP 2: undeclared nulls are stripped and the clearable set holds no email; KEEP 5: search pages over a total order; KEEP 2: unknown references are refused before writing and duplicates are saved once; 11 of 24 tests kept
- `test_reference_carry.py`: KEEP 1: identity numbers are carried masked, never bare; KEEP 1: the device fix and GPS address never become the artisan's stated place; KEEP 1: no artisan answer or name crosses from an interview; KEEP 2: the designer's own answers are never overwritten by a carry; KEEP 1: the photograph lookup carries nothing a media entitlement would gate; KEEP 1: prototypes from another workshop or deleted ones carry nothing; KEEP 2: stage one refuses a craft that is not on the list; 13 of 111 tests kept
- `test_reference_offset.py`: KEEP 5: reference pages reach the end and the offset is bounded; 2 of 3 tests kept
- `test_reference_registry.py`: KEEP 2: the registry is sound with its cascades; 1 of 26 tests kept
- `test_reference_resolver.py`: KEEP 1: unknown scopes and models are refused and a typed participant narrows to nothing; KEEP 2: designer corrections survive and copies are never replaced; KEEP 1: unreadable records look missing and scopes never widen past the workshop or the account; KEEP 6: a stage one save without a title does not 500; 11 of 51 tests kept

## Vocabularies, provenance, ledger, measurements, rich text and tool links

15 files and 398 tests before; 15 files and 101 tests after.

### Deleted tests

`test_controlled_vocabularies.py`

- `test_the_registry_is_still_sound`: registry meta checks and picker details
- `test_a_tool_has_a_controlled_family_beside_its_free_text_type`: registry meta checks and picker details
- `test_the_tool_families_are_the_ones_this_repository_actually_documents`: registry meta checks and picker details
- `test_a_survey_place_is_typed_from_the_vocabulary_the_registry_already_has`: registry meta checks and picker details
- `test_an_iteration_names_every_problem_area_it_touched_not_just_one`: registry meta checks and picker details
- `test_a_token_the_registry_has_never_seen_still_prints_rather_than_vanishing`: registry meta checks and picker details
- `test_the_tool_picker_reaches_the_whole_documented_catalogue`: registry meta checks and picker details
- `test_the_process_picker_stays_inside_the_workshop`: registry meta checks and picker details
- `test_the_bundled_android_asset_is_the_registry_it_claims_to_be`: registry meta checks and picker details
- `test_a_new_tool_token_moves_the_asset_and_not_the_version`: registry meta checks and picker details

`test_entry_provenance.py`

- `test_a_field_nobody_recorded_an_author_for_stays_unattributed`: provenance resolution variants
- `test_re_pointing_a_reference_does_not_leave_the_old_records_author_behind`: provenance resolution variants
- `test_a_value_hydration_did_not_write_is_never_stamped`: provenance resolution variants
- `test_the_sync_protocols_own_keys_are_never_stamped`: provenance resolution variants
- `test_an_empty_answer_is_not_an_authorship_claim`: provenance resolution variants
- `test_a_row_written_before_the_column_reads_as_no_answer_rather_than_raising`: provenance resolution variants
- `test_resolution_is_keyed_by_entry_id_so_a_re_sort_cannot_misalign_it`: provenance resolution variants
- `test_display_names_are_filled_in_from_one_query_and_a_deleted_account_keeps_its_id`: provenance resolution variants
- `test_no_query_is_issued_when_every_stamp_already_has_a_name`: provenance resolution variants
- `test_an_admin_sees_the_workshops_value_beside_the_records_current_one`: admin comparison display
- `test_a_deleted_record_reads_as_deleted_rather_than_disappearing`: admin comparison display
- `test_a_reference_this_build_cannot_resolve_is_not_reported_as_a_deletion`: admin comparison display
- `test_a_reference_stamp_with_no_record_id_is_not_reported_as_a_deletion`: admin comparison display
- `test_the_photograph_is_loaded_so_every_portrait_is_not_reported_as_drift`: admin comparison display
- `test_a_designer_typed_field_is_not_offered_a_canonical_comparison`: admin comparison display
- `test_this_feature_did_not_quietly_stop_the_copy`: admin comparison display
- `test_the_two_sources_are_the_two_sources`: admin comparison display

`test_entry_provenance_readers.py`

- `test_the_workshop_detail_route_resolves_the_overlay`: overlay wiring checks
- `test_the_stage_list_route_resolves_the_overlay`: overlay wiring checks
- `test_the_single_stage_route_resolves_the_overlay`: overlay wiring checks
- `test_a_stage_nobody_has_saved_yet_still_carries_the_bucket`: overlay wiring checks
- `test_every_collection_row_is_addressed_by_its_own_entry_id`: overlay wiring checks
- `test_the_provenance_bucket_is_beside_the_data_and_never_inside_it`: overlay wiring checks
- `test_the_report_builder_resolves_the_overlay`: overlay wiring checks
- `test_the_report_load_path_resolves_display_names`: overlay wiring checks
- `test_an_admin_sees_both_the_stamps_and_the_canonical_values`: overlay wiring checks
- `test_the_wire_shape_the_handset_syncs_is_the_one_it_parses`: overlay wiring checks
- `test_the_rating_ledger_takes_a_label_and_a_gate_and_no_third_field`: reader shape checks
- `test_the_ranked_list_loader_takes_a_label_and_a_gate_and_no_third_field`: reader shape checks
- `test_the_pool_directory_takes_the_gate_and_serves_no_stage_field`: reader shape checks
- `test_the_keys_this_fence_is_built_on_are_real_registry_fields`: reader shape checks
- `test_reading_the_repository_is_open_for_every_role`: reader shape checks
- `test_no_record_reader_can_serve_a_stale_value_because_there_is_no_overlay`: reader shape checks
- `test_the_inspector_read_resolves_the_overlay`: reader shape checks
- `test_the_approving_authoritys_read_resolves_the_overlay`: reader shape checks
- `test_the_officer_supervision_read_resolves_the_overlay`: reader shape checks
- `test_the_roster_import_reads_an_ordinal_and_a_reference_and_no_third_thing`: source sweeps of other readers
- `test_the_sanction_register_takes_two_booleans_and_a_list_of_labels`: source sweeps of other readers
- `test_the_registers_progress_column_is_counts_and_carries_no_value_and_no_author`: source sweeps of other readers
- `test_the_search_index_serves_search_text_and_no_value_or_author_off_the_row`: source sweeps of other readers
- `test_taking_the_designer_off_serves_no_value_and_no_author`: source sweeps of other readers
- `test_the_oversight_service_still_reads_stage_entries_in_exactly_one_place`: source sweeps of other readers
- `test_no_new_reader_of_stage_entries_appeared_without_resolving_provenance`: source sweeps of other readers
- `test_record_level_field_provenance_is_still_the_records_own_and_was_not_duplicated_here`: source sweeps of other readers

`test_ledger_atomicity.py`

- `test_the_successful_edit_still_writes_both_halves`: happy paths
- `test_a_successful_approval_still_moves_the_status`: happy paths
- `test_the_successful_interview_save_still_writes_every_half`: happy paths

`test_measurement_provenance.py`

- `test_the_four_methods_and_nothing_else`: vocabulary and marker helpers
- `test_only_an_irreproducible_reading_needs_a_person_to_accept_it`: vocabulary and marker helpers
- `test_reproducibility_is_three_valued_and_typed_is_the_third`: vocabulary and marker helpers
- `test_the_honest_unknown_is_spelled_the_same_word_as_the_layer_table_uses`: vocabulary and marker helpers
- `test_a_method_marker_may_only_name_a_dimension_column`: vocabulary and marker helpers
- `test_the_geometry_techniques_are_the_two_the_clients_can_actually_produce`: vocabulary and marker helpers
- `test_a_confidence_the_model_gave_travels`: vocabulary and marker helpers
- `test_a_confidence_the_model_did_not_give_stays_missing`: vocabulary and marker helpers
- `test_a_number_the_model_wrote_as_a_string_is_still_a_number`: vocabulary and marker helpers
- `test_the_confidence_is_never_labelled_calibrated`: vocabulary and marker helpers
- `test_a_marker_nobody_can_read_is_unrecorded_and_never_typed`: vocabulary and marker helpers
- `test_a_marker_that_names_a_method_is_taken_at_its_word`: vocabulary and marker helpers
- `test_a_vision_marker_round_trips_through_the_wire_unchanged`: vocabulary and marker helpers
- `test_the_provider_and_the_marker_spell_the_confidence_differently_on_purpose`: vocabulary and marker helpers
- `test_only_a_technique_the_geometry_actually_has_is_recorded`: vocabulary and marker helpers
- `test_a_stamp_always_states_a_method_and_omits_what_it_does_not_know`: vocabulary and marker helpers
- `test_a_caller_with_nothing_to_say_has_to_say_unrecorded_deliberately`: vocabulary and marker helpers
- `test_a_marker_naming_something_that_is_not_a_dimension_is_dropped_in_silence`: reader request and response details
- `test_a_save_that_touches_no_dimension_gets_no_stamps`: reader request and response details
- `test_the_marker_body_key_is_the_one_both_halves_name`: reader request and response details
- `test_a_grid_reading_says_what_produced_it`: reader request and response details
- `test_the_value_is_still_exactly_where_every_shipped_client_reads_it`: reader request and response details
- `test_a_model_that_reported_no_confidence_reports_none`: reader request and response details
- `test_prose_instead_of_json_still_carries_its_provenance`: reader request and response details
- `test_an_unconfigured_server_still_names_the_model_it_would_have_used`: reader request and response details
- `test_the_dimensions_a_client_may_ask_about`: reader request and response details
- `test_no_dimension_means_the_length_and_breadth_pair`: reader request and response details
- `test_a_caller_cannot_write_the_prompt`: reader request and response details
- `test_the_prompt_still_asks_for_the_dimension_that_was_requested`: reader request and response details
- `test_a_researcher_reaches_the_reader_and_gets_the_provenance_with_the_number`: reader request and response details
- `test_an_unconfigured_provider_is_a_503_naming_the_setting_and_not_a_cheerful_200`: reader request and response details
- `test_a_provider_that_answered_and_failed_is_still_a_200`: reader request and response details
- `test_the_queue_will_not_be_asked_to_write_a_dimension_nobody_saw`: queue and stamping variants
- `test_a_transcription_request_is_untouched`: queue and stamping variants
- `test_an_upload_asking_for_nothing_is_untouched`: queue and stamping variants
- `test_a_model_reading_is_stored_as_a_model_reading_beside_the_person_who_accepted_it`: queue and stamping variants
- `test_the_skip_set_entry_for_the_marker_is_redundancy_and_no_behaviour_can_observe_it`: queue and stamping variants
- `test_a_dimension_nobody_declared_a_method_for_says_so_in_that_word`: queue and stamping variants
- `test_a_trailing_zero_is_not_a_change_and_therefore_not_a_downgrade`: queue and stamping variants
- `test_a_malformed_marker_is_unrecorded_and_never_typed_in_the_record_too`: queue and stamping variants
- `test_a_marker_naming_a_column_the_save_is_not_writing_stamps_nothing`: queue and stamping variants
- `test_the_marker_is_not_logged_as_an_edit_somebody_made`: queue and stamping variants
- `test_the_schemas_accept_the_marker_the_endpoint_hands_out`: queue and stamping variants
- `test_a_photo_geometry_technique_this_server_does_not_know_is_refused`: validator variants
- `test_a_technique_on_a_reading_that_has_no_geometry_is_refused`: validator variants
- `test_a_marker_key_a_newer_server_added_is_ignored_rather_than_refused`: validator variants
- `test_the_two_shape_failures_belong_to_the_annotation_and_not_to_this_validator`: validator variants
- `test_all_four_bodies_refuse_and_not_only_the_update_pair`: validator variants
- `test_every_refusal_names_the_key_the_value_and_what_to_send_instead`: validator variants
- `test_the_record_sheet_says_a_machine_estimated_it`: display and wiring checks
- `test_the_cell_names_which_number_when_the_numbers_disagree`: display and wiring checks
- `test_the_two_machine_methods_read_differently_because_they_mean_different_things`: display and wiring checks
- `test_a_number_with_nothing_to_declare_prints_as_a_bare_number`: display and wiring checks
- `test_the_csv_download_carries_the_same_claim_as_the_screen`: display and wiring checks
- `test_a_tool_says_it_too_and_the_read_side_has_caught_up_with_its_height`: display and wiring checks
- `test_an_accepted_photo_geometry_reading_on_a_tool_height_round_trips`: display and wiring checks
- `test_the_queue_records_the_reading_and_writes_no_dimension_with_it`: display and wiring checks
- `test_nothing_in_this_module_can_write_read_or_wait_for_anything`: display and wiring checks
- `test_the_geometry_path_needs_no_server_to_state_its_method`: display and wiring checks
- `test_the_layer_vocabulary_did_not_quietly_gain_a_measurement_kind`: display and wiring checks
- `test_the_response_is_json_serialisable_exactly_as_the_clients_will_receive_it`: display and wiring checks

`test_process_product_cascade.py`

- `test_the_filtered_list_holds_several_and_nothing_selects_one`: cascade wiring and registry meta checks
- `test_without_a_product_the_workshops_whole_process_list_is_offered`: cascade wiring and registry meta checks
- `test_the_narrowing_is_a_where_clause_and_not_a_filter_over_a_fetched_page`: cascade wiring and registry meta checks
- `test_the_product_id_is_not_sent_through_the_roster_resolver`: cascade wiring and registry meta checks
- `test_the_process_model_declares_the_parent_column_the_cascade_needs`: cascade wiring and registry meta checks
- `test_no_model_declares_two_parents`: cascade wiring and registry meta checks
- `test_every_cascading_field_points_at_a_model_that_can_honour_it`: cascade wiring and registry meta checks
- `test_a_model_that_still_cannot_be_filtered_still_says_so`: cascade wiring and registry meta checks

`test_process_refusal_leaves_no_revision.py`

- `test_a_legitimate_field_edit_still_writes_exactly_one_revision_with_the_right_author`: happy paths
- `test_deleting_a_step_still_writes_the_step_revision_that_names_what_was_there`: happy paths
- `test_a_contributor_may_still_fill_an_empty_field_and_it_is_audited`: happy paths

`test_rich_text.py`

- `test_json_omits_defaults_to_keep_the_column_small`: parser and normaliser details
- `test_every_mark_survives`: parser and normaliser details
- `test_a_plain_string_reads_as_an_unformatted_document`: parser and normaliser details
- `test_a_bare_block_list_is_accepted`: parser and normaliser details
- `test_a_bare_string_inside_the_block_list_becomes_a_paragraph`: parser and normaliser details
- `test_nothing_shaped_like_a_document_produces_an_empty_one`: parser and normaliser details
- `test_a_scalar_is_preserved_as_text_rather_than_discarded`: parser and normaliser details
- `test_an_unknown_mark_is_dropped_not_fatal`: parser and normaliser details
- `test_an_unknown_block_kind_degrades_to_a_paragraph`: parser and normaliser details
- `test_an_unknown_alignment_degrades_to_left`: parser and normaliser details
- `test_levels_are_clamped_to_their_legal_range`: parser and normaliser details
- `test_a_paragraph_never_keeps_a_level`: parser and normaliser details
- `test_an_astral_character_survives`: parser and normaliser details
- `test_a_newline_inside_a_span_becomes_a_space`: parser and normaliser details
- `test_an_editor_that_was_focused_and_left_alone_is_empty`: parser and normaliser details
- `test_the_registry_treats_a_blank_rich_document_as_unfilled`: parser and normaliser details
- `test_coercion_normalises_through_the_model`: parser and normaliser details
- `test_plain_text_keeps_list_markers`: rendering details
- `test_ordered_numbering_restarts_after_a_paragraph`: rendering details
- `test_summary_is_one_line_and_bounded`: rendering details
- `test_consecutive_list_items_merge_into_one_block`: rendering details
- `test_switching_list_kind_starts_a_new_block`: rendering details
- `test_marks_reach_the_report_runs`: rendering details
- `test_a_span_mixing_scripts_becomes_two_runs_keeping_its_marks`: rendering details
- `test_alignment_reaches_the_paragraph`: rendering details
- `test_a_heading_becomes_a_heading_block_with_a_legal_bookmark`: rendering details
- `test_a_quote_becomes_a_quote_styled_paragraph`: rendering details
- `test_empty_blocks_are_dropped_and_do_not_split_a_list`: rendering details
- `test_an_empty_document_renders_no_blocks`: rendering details
- `test_plain_runs_flattens_for_a_table_cell`: rendering details
- `test_plain_runs_never_returns_empty`: rendering details
- `test_preview_resolves_marks_to_booleans`: rendering details
- `test_a_vertical_mark_reaches_the_report_run`: rendering details
- `test_a_span_claiming_both_vertical_marks_resolves_to_superscript`: rendering details
- `test_a_highlight_reaches_the_report_run_and_the_preview`: rendering details
- `test_a_vertical_mark_survives_the_json_round_trip`: rendering details
- `test_an_image_block_round_trips_with_its_id_and_width`: rendering details
- `test_an_image_with_no_media_id_is_dropped`: rendering details
- `test_an_image_is_filled_even_with_no_caption`: rendering details
- `test_every_block_kind_is_renderable_by_every_consumer`: rendering details

`test_rich_text_stored_columns.py`

- `test_none_stays_none`: encoder and detector details
- `test_empty_string_stays_empty`: encoder and detector details
- `test_plain_prose_is_returned_by_identity`: encoder and detector details
- `test_prose_that_merely_looks_structural_is_left_alone`: encoder and detector details
- `test_non_strings_are_not_touched`: encoder and detector details
- `test_what_the_web_editor_actually_writes_flattens`: encoder and detector details
- `test_list_markers_survive_the_flattening`: encoder and detector details
- `test_a_json_column_value_flattens_too`: encoder and detector details
- `test_from_json_would_have_returned_the_json_as_prose`: encoder and detector details
- `test_from_stored_text_parses_it_instead`: encoder and detector details
- `test_from_stored_text_still_reads_real_prose_as_prose`: encoder and detector details
- `test_from_stored_text_on_none_is_the_empty_document`: encoder and detector details
- `test_the_encoder_and_the_detector_agree`: encoder and detector details
- `test_a_formatted_document_is_stored_as_the_shape_the_web_writes`: encoder and detector details
- `test_non_latin_prose_is_not_escaped_into_unreadability`: encoder and detector details
- `test_an_unformatted_document_is_stored_as_bare_prose`: encoder and detector details
- `test_alignment_alone_counts_as_formatting`: encoder and detector details
- `test_an_empty_document_stores_as_null_not_empty_string`: encoder and detector details
- `test_a_document_that_is_only_a_photograph_still_stores`: encoder and detector details
- `test_an_ordinary_word_needs_one_needle`: search needle details
- `test_a_quote_needs_the_escaped_needle_too`: search needle details
- `test_a_newline_needs_the_escaped_needle_too`: search needle details
- `test_the_escaped_needle_still_gets_like_escaping`: search needle details
- `test_a_word_inside_a_span_is_still_found_by_the_plain_needle`: search needle details
- `test_the_two_recall_gaps_that_stay_open_are_pinned_here`: search needle details
- `test_cell_flattens_a_stored_document`: cell flattening variants
- `test_cell_flattens_bare_json_too`: cell flattening variants
- `test_cell_is_unchanged_for_everything_it_handled_before`: cell flattening variants
- `test_a_formatted_answer_is_written_as_prose`: cell flattening variants
- `test_plain_prose_is_written_exactly_as_before`: cell flattening variants
- `test_an_unanswered_question_still_prints_an_empty_answer`: cell flattening variants

`test_spoken_language.py`

- `test_mixed_and_automatic_send_no_language_to_scribe`: language parsing and bookkeeping details
- `test_a_choice_is_read_from_names_and_codes_and_anything_else_is_automatic`: language parsing and bookkeeping details
- `test_a_new_language_misses_the_cache_and_automatic_keeps_the_old_key`: language parsing and bookkeeping details
- `test_scribes_language_probability_is_kept`: language parsing and bookkeeping details
- `test_the_client_list_is_the_servers_list`: language parsing and bookkeeping details
- `test_retranscribe_stores_the_choice_and_queues_a_new_run`: language parsing and bookkeeping details
- `test_each_version_remembers_what_it_was_asked_for_and_how_sure_scribe_was`: language parsing and bookkeeping details
- `test_the_suggestion_prefers_the_artisan_then_the_researcher`: language parsing and bookkeeping details

`test_standard_values.py`

- `test_codes_are_unique_and_no_spelling_means_two_entries`: vocabulary and display details
- `test_bengali_is_the_standard_spelling_and_codes_are_standard`: vocabulary and display details
- `test_the_tradition_codes_are_the_prisma_enum`: vocabulary and display details
- `test_the_tradition_list_is_the_owners_three_and_the_retired_codes_read_as_them`: vocabulary and display details
- `test_the_web_copy_is_the_same_bytes`: vocabulary and display details
- `test_the_display_shape`: vocabulary and display details
- `test_apply_phone_splits_an_old_build_value_and_a_new_build_pair`: vocabulary and display details
- `test_apply_phone_takes_a_code_change_alone`: vocabulary and display details
- `test_apply_gender_tool_and_interview_values`: vocabulary and display details
- `test_catalogue_serves_the_lists_without_aliases`: vocabulary and display details
- `test_records_print_the_phone_with_its_code`: vocabulary and display details
- `test_the_script_is_dry_by_default_and_reports_every_unmappable_value`: vocabulary and display details

`test_tool_artisan_surfaces_db.py`

- `test_the_unified_search_document_names_and_files_a_tool_under_every_artisan_head_first`: search and browse variants
- `test_a_browse_row_and_its_search_name_every_artisan_of_the_tool`: search and browse variants
- `test_the_tool_artisans_list_leads_with_the_head_once`: search and browse variants
- `test_search_tool_results_carry_every_link_head_first`: search and browse variants

`test_tool_link_lists.py`

- `test_an_absent_list_is_none_and_not_an_empty_list`: parsing and derivation details
- `test_an_empty_list_survives_the_parse_and_is_marked_as_sent`: parsing and derivation details
- `test_the_validator_does_not_fire_for_a_field_nobody_sent`: parsing and derivation details
- `test_the_two_keys_never_reach_prisma`: parsing and derivation details
- `test_an_absent_key_pops_to_none_and_an_empty_list_pops_to_empty`: parsing and derivation details
- `test_duplicates_collapse_keeping_the_first_occurrence`: parsing and derivation details
- `test_blank_ids_are_dropped_and_a_list_of_only_blanks_clears`: parsing and derivation details
- `test_surrounding_whitespace_does_not_make_a_second_id`: parsing and derivation details
- `test_a_create_derives_the_singular_columns_from_the_first_of_each_list`: parsing and derivation details
- `test_the_joined_name_overrides_the_craft_name_in_the_same_body`: parsing and derivation details
- `test_the_joined_name_is_not_re_title_cased`: parsing and derivation details
- `test_artisan_name_and_place_are_left_to_the_body`: parsing and derivation details
- `test_a_create_writes_one_link_row_per_id_in_order`: parsing and derivation details
- `test_a_create_that_mentions_no_list_writes_no_link_row_and_re_reads_nothing`: parsing and derivation details
- `test_a_create_that_states_an_empty_selection_deletes_nothing`: parsing and derivation details
- `test_the_creator_of_a_tool_may_link_any_artisan`: parsing and derivation details
- `test_the_bound_the_route_enforces_is_the_one_both_tool_schemas_declare`: parsing and derivation details
- `test_the_refusal_leaves_the_dict_it_was_handed_untouched`: parsing and derivation details
- `test_a_join_exactly_at_the_bound_is_stored`: parsing and derivation details
- `test_the_name_the_route_stores_is_one_its_own_update_schema_takes_back`: parsing and derivation details
- `test_a_patch_that_mentions_neither_list_leaves_both_link_sets_alone`: patch variants
- `test_a_patch_that_mentions_neither_list_never_reaches_for_a_join_delegate`: patch variants
- `test_a_patch_may_send_one_list_and_leave_the_other_alone`: patch variants
- `test_clearing_the_links_does_not_touch_the_denormalised_columns`: patch variants
- `test_the_link_writes_go_through_the_transaction_and_not_the_module_singleton`: patch variants
- `test_a_patch_writes_the_links_before_the_row_so_the_response_describes_them`: patch variants
- `test_the_pop_happens_before_the_guard_so_the_ledger_sees_the_derived_columns`: patch variants
- `test_a_non_owner_restating_the_stored_selection_is_not_refused`: patch variants
- `test_tick_order_alone_is_not_a_change_of_the_relation`: patch variants
- `test_a_non_owner_may_fill_an_empty_relation`: patch variants
- `test_a_populated_craft_name_over_an_empty_join_is_a_populated_relation`: patch variants
- `test_the_refused_craft_rewrite_leaves_the_name_column_alone`: patch variants
- `test_an_empty_craft_name_over_an_empty_join_is_still_an_empty_relation`: patch variants
- `test_a_populated_artisan_name_does_not_lock_the_artisan_relation`: patch variants
- `test_a_privileged_caller_is_not_asked_the_relation_question`: patch variants
- `test_an_unchanged_set_writes_no_audit_row`: guard plumbing and legacy body variants
- `test_the_relation_guard_reads_through_the_transaction`: guard plumbing and legacy body variants
- `test_the_route_reports_the_derived_craft_name_to_the_edit_guard`: guard plumbing and legacy body variants
- `test_nothing_is_reported_as_derived_when_no_list_was_sent`: guard plumbing and legacy body variants
- `test_the_derived_name_is_withheld_from_the_contributor_guard_and_from_nothing_else`: guard plumbing and legacy body variants
- `test_a_non_owner_may_resave_a_tool_linked_to_somebody_elses_artisan`: guard plumbing and legacy body variants
- `test_a_privileged_caller_pays_no_query_for_the_already_linked_set`: guard plumbing and legacy body variants
- `test_the_link_manager_gate_grants_an_outranking_professor`: guard plumbing and legacy body variants
- `test_a_legacy_body_that_moves_the_craft_scalar_rewrites_the_join`: guard plumbing and legacy body variants
- `test_a_legacy_body_restating_the_stored_craft_touches_no_join_delegate`: guard plumbing and legacy body variants
- `test_a_legacy_body_says_nothing_about_the_artisan_set`: guard plumbing and legacy body variants
- `test_a_modern_body_that_states_both_keys_is_not_second_guessed`: guard plumbing and legacy body variants
- `test_the_relations_tuple_serves_both_link_arrays_back`: ordering, scope and schema details
- `test_craft_links_come_back_in_the_order_craft_name_records`: ordering, scope and schema details
- `test_a_link_whose_craft_was_renamed_since_the_save_is_appended_not_dropped`: ordering, scope and schema details
- `test_artisan_links_come_back_oldest_first`: ordering, scope and schema details
- `test_the_ordering_walks_a_whole_page_and_tolerates_a_tool_with_no_links`: ordering, scope and schema details
- `test_absent_means_every_craft_not_none_of_them`: ordering, scope and schema details
- `test_both_spellings_clients_build_are_accepted`: ordering, scope and schema details
- `test_ids_are_deduplicated_in_first_seen_order`: ordering, scope and schema details
- `test_there_is_no_reserved_none_token_on_this_filter`: ordering, scope and schema details
- `test_the_plural_scope_narrows_through_and_filters_and_leaves_the_singular_alone`: ordering, scope and schema details
- `test_the_plural_scope_is_absent_from_the_query_when_nobody_sent_it`: ordering, scope and schema details
- `test_the_migration_creates_the_table_the_model_declares`: ordering, scope and schema details
- `test_the_backfill_gives_every_tool_that_names_a_craft_its_link`: ordering, scope and schema details
- `test_the_model_mirrors_tool_artisan_column_for_column`: ordering, scope and schema details
- `test_both_back_relations_are_declared_and_spelled_the_way_their_siblings_are`: ordering, scope and schema details

`test_tool_multi_scope_db.py`

- `test_a_tool_filed_at_a_workshop_none_of_its_artisans_belong_to_still_shows_there`: filter variants
- `test_selecting_one_artisan_includes_its_shared_tool_everywhere_it_is_filtered`: filter variants
- `test_an_artisan_and_workshop_filter_combination_narrows_both_ways`: filter variants
- `test_a_workshop_report_costs_the_same_statements_for_one_shared_tool_or_six`: statement counts, performance

`test_tool_scope_vectors.py`

- `test_the_tool_sheet_names_every_artisan_and_workshop`: clause and index details
- `test_the_link_tables_are_matched_as_well_as_the_scalar_columns`: clause and index details
- `test_the_workshop_clause_reaches_through_both_artisan_paths`: clause and index details
- `test_an_empty_selection_matches_nothing`: clause and index details
- `test_the_browser_clause_admits_a_members_tool_from_any_workshop`: clause and index details
- `test_the_search_index_takes_every_workshop_the_titles_name`: clause and index details
- `test_the_search_index_reads_the_scalar_workshop_columns_too`: clause and index details

### Parametrize lists cut down

- `test_controlled_vocabularies.py::test_an_existing_free_text_answer_survives_the_new_enum_beside_it`: 4 to 3 cases

### Kept

- `test_controlled_vocabularies.py`: KEEP 2: free-text answers and old rows survive the new enums; a bad value never takes the row with it; KEEP 3: the bundled Android registry asset matches the server; 4 of 14 tests kept
- `test_entry_provenance.py`: KEEP 2: field provenance is attributed correctly, never erased by a stale handset, never crosses workshops; 6 of 23 tests kept
- `test_entry_provenance_readers.py`: KEEP 1: provenance and identities never leak to designers, rankings, browsers, sheets, archives or search; KEEP 1: inspector, authority and officer reads are read-only; 9 of 36 tests kept
- `test_ledger_atomicity.py`: KEEP 2: a failed write takes its audit row down with it and the ledger never records half a save; 7 of 10 tests kept
- `test_measurement_provenance.py`: KEEP 2: confidences are never clamped, invented or forged, and provenance cannot be edited after the fact; KEEP 2: every touched dimension states its method, untouched ones keep theirs, overtyping makes it the person's; KEEP 1: grid reads are gated, bounded and write nothing; KEEP 2: the marker never reaches the database as a column; KEEP 3: bad method, technique and confidence markers are refused; 20 of 81 tests kept
- `test_process_product_cascade.py`: KEEP 1: a process list offers only the chosen product's processes; 2 of 10 tests kept
- `test_process_refusal_leaves_no_revision.py`: KEEP 2: refused edits leave no revision and name nobody; 3 of 6 tests kept
- `test_rich_text.py`: KEEP 2: rich documents round-trip, strip illegal code points and stay bounded; KEEP 2: a superscript reaches the generated docx and pdf; 5 of 45 tests kept
- `test_rich_text_stored_columns.py`: KEEP 2: stored documents read back as prose, keep their marks and never reach a file as JSON; 4 of 35 tests kept
- `test_spoken_language.py`: KEEP 5: the chosen language is sent and used for the recording; KEEP 2: retranscribing keeps the old version; 3 of 11 tests kept
- `test_standard_values.py`: KEEP 3: the shared standard value vectors; KEEP 2: phone writes refuse bad numbers, keep legacy values and clear together; KEEP 2: every write route applies the standard values; KEEP 3: the shared files match their digest and the sibling; KEEP 2: the script never touches updatedAt; 10 of 22 tests kept
- `test_tool_artisan_surfaces_db.py`: KEEP 2: reports and lists name every artisan of a tool; 2 of 6 tests kept
- `test_tool_link_lists.py`: KEEP 2: explicit nulls, unseen ids and over-long selections are refused before any write; KEEP 1: patches replace atomically and non-owners cannot wipe or rewrite links; KEEP 2: clearing is audited, foreign artisans cannot be added, unseen ids are a 404; KEEP 2: the migration is additive and re-runnable; 18 of 80 tests kept
- `test_tool_multi_scope_db.py`: KEEP 2: shared tools show once per scope and never through a workshop the user cannot see; 4 of 8 tests kept
- `test_tool_scope_vectors.py`: KEEP 3: tool scope matches the shared vectors; KEEP 1: a visibility rule is carried into both artisan paths; 4 of 11 tests kept

## Artisans, cards, duplicates, merges and crafts

14 files and 186 tests before; 13 files and 91 tests after.

### Deleted files

- `test_artisan_card_labels.py`: event labels, file-name convention covered by test_naming, and FastAPI wiring (3 tests)

### Deleted tests

`test_artisan_card.py`

- `test_the_alphabet_is_crockford_and_qr_alphanumeric`: alphabet constant, no branching
- `test_new_codes_are_random_crockford_and_unique`: randomness of new codes, library behaviour
- `test_active_needs_the_flag_and_a_long_enough_key`: config defaults and flag plumbing
- `test_the_config_defaults`: config defaults and flag plumbing
- `test_the_qr_is_version_3_at_level_q_and_the_svg_is_the_printed_symbol`: QR version and SVG output are segno's behaviour

`test_artisan_card_routes.py`

- `test_status_says_enabled_with_the_issuer`: status flag echo
- `test_the_backfill_is_a_dry_run_by_default_and_idempotent`: one-off backfill dry run
- `test_an_unknown_artisan_has_no_card`: plain 404 for an unknown id
- `test_an_f_card_with_no_link_and_no_channel_is_the_same_404`: same 404 rule as test 8
- `test_the_sheet_prints_ten_to_an_a4_page`: sheet layout
- `test_a_sheet_naming_an_unprintable_artisan_prints_nothing`: sheet edge case covered by the resolve refusals
- `test_the_register_list_carries_the_card`: register list field presence

`test_artisan_duplicates_api.py`

- `test_the_kill_switch_turns_the_hold_off`: kill-switch plumbing
- `test_an_edit_rescores_and_a_dismissal_survives_it`: rescoring detail covered by the hold tests

`test_artisan_duplicates_scoring.py`

- `test_vectors_cover_the_cases_the_contract_names`: meta check on the vector file
- `test_shared_skeletons`: component vectors covered by the pair vectors
- `test_shared_name_similarity`: component vectors covered by the pair vectors
- `test_skeletons`: internal helpers covered by the vectors
- `test_name_normalisation_drops_honorifics_and_aliases`: internal helpers covered by the vectors
- `test_an_initial_matches_a_token_with_its_letter`: internal helpers covered by the vectors
- `test_bands`: internal helpers covered by the vectors

`test_artisan_form_contract.py`

- `test_the_module_speaks_the_contracts_key_value_and_dates`: contract constants, no branching
- `test_the_module_speaks_the_contracts_required_answers`: contract constants, no branching
- `test_an_edit_counts_the_stored_date_but_never_an_explicit_null`: helper covered by test 13
- `test_an_old_shape_create_without_the_dates_lands_as_before`: same old-shape rule as test 4
- `test_an_old_shape_edit_of_a_legacy_record_lands_as_before`: same old-shape rule as test 4
- `test_an_edit_of_a_record_saved_before_the_rule_asks_for_both_dates`: same stored-value rule as test 13
- `test_an_edit_counts_the_stored_pehchan_answer`: same stored-value rule as test 13
- `test_each_client_draws_the_declared_labels_in_the_declared_order`: client labels and copy
- `test_each_client_carries_the_declared_copy_and_none_of_the_retired_words`: client labels and copy
- `test_both_clients_send_the_key_on_every_save`: source-text check of the clients

`test_artisan_import.py`

- `test_an_imported_artisan_is_filed_under_the_design_workshop_and_not_a_field_workshop`: filing and stage plumbing covered by test 1
- `test_the_roster_goes_through_save_stage_with_the_two_flags_that_matter`: filing and stage plumbing covered by test 1
- `test_a_participant_entry_names_the_artisan_by_reference_and_nothing_else`: filing and stage plumbing covered by test 1
- `test_a_second_upload_continues_the_roster_rather_than_colliding_with_it`: same idempotency as test 5
- `test_every_imported_artisan_carries_the_venue_fix_and_a_null_subject_pin`: location metadata detail
- `test_an_imported_location_says_it_came_from_an_import`: location metadata detail
- `test_the_import_metadata_keys_cannot_be_read_as_a_stated_address`: location metadata detail
- `test_the_row_supplies_the_stated_address_and_the_workshop_supplies_the_coordinate`: location metadata detail
- `test_a_linked_artisan_is_not_refiled_into_this_workshop`: link reporting variants of test 11
- `test_an_artisan_already_on_this_workshop_is_reported_as_matched_rather_than_linked`: link reporting variants of test 11
- `test_a_known_craft_is_resolved_to_its_id`: craft id lookup, covered by test 18
- `test_the_counts_in_the_ledger_and_the_response_agree`: same balance as test 25
- `test_the_stage_chunk_stays_under_the_stage_row_bound`: stage chunking internals
- `test_the_importer_writes_no_stage_entry_of_its_own`: stage chunking internals

`test_artisan_merge.py`

- `test_a_pair_merges_again_after_an_undo`: re-merge after undo, covered by tests 1 and 2

`test_artisan_merge_registry.py`

- `test_the_registry_names_real_tables_and_columns`: meta check on the registry

`test_artisan_xlsx.py`

- `test_the_pro_forma_opens_without_repair`: template content, covered by the round trip
- `test_the_pro_forma_carries_no_example_artisans`: template content, covered by the round trip
- `test_every_heading_the_pro_forma_prints_is_a_heading_the_parser_recognises`: template content, covered by the round trip
- `test_no_two_columns_answer_to_the_same_heading`: template content, covered by the round trip
- `test_the_details_sheets_labels_do_not_collide_with_the_questionnaire_detail_keys`: template content, covered by the round trip
- `test_the_help_sheet_says_the_file_contains_aadhaar_numbers`: template content, covered by the round trip
- `test_the_pro_formas_own_example_numbers_would_pass_their_checksum`: template content, covered by the round trip
- `test_the_pro_forma_is_named_after_the_workshop_when_there_is_one`: template content, covered by the round trip
- `test_a_sheet_with_a_name_column_and_no_aadhaar_column_refuses_with_its_own_sentence`: refusal wording
- `test_an_old_xls_gets_the_save_as_message_and_a_pdf_gets_the_other_one`: refusal wording
- `test_an_empty_upload_names_the_artisan_pro_forma`: refusal wording
- `test_a_sheet_with_the_right_headings_and_nothing_under_them_says_so`: refusal wording
- `test_a_formula_with_no_cached_result_is_reported_as_a_formula_not_as_blank`: warning wording
- `test_an_age_column_is_ignored_and_says_so_once_rather_than_once_per_row`: warning wording
- `test_a_blank_state_falls_back_to_the_workshops_and_says_so`: warning wording
- `test_an_unresolvable_district_names_the_state_it_was_checked_against`: warning wording
- `test_a_bad_pincode_is_a_warning_and_the_row_still_imports`: warnings that still import the row
- `test_experience_out_of_range_is_dropped_with_a_warning_rather_than_refusing_the_row`: warnings that still import the row
- `test_an_unreadable_date_of_birth_is_a_warning_and_the_row_still_imports`: warnings that still import the row
- `test_a_day_first_date_is_read_day_first`: warnings that still import the row
- `test_a_pehchan_number_beside_a_no_is_dropped_and_says_so`: Pehchan flag derivation detail
- `test_a_yes_with_no_number_becomes_a_no_and_says_so`: Pehchan flag derivation detail
- `test_an_unanswered_pehchan_flag_is_worked_out_from_the_number`: Pehchan flag derivation detail
- `test_the_details_sheet_carries_the_workshop_id_back_out_again`: details sheet plumbing
- `test_a_workbook_with_no_details_sheet_is_read_anyway`: details sheet plumbing

`test_craft_catalogue_api.py`

- `test_merge_repoints_artisans_tools_workshops_and_media`: same merge rule as test 6
- `test_an_artisan_with_an_unknown_typed_craft_is_kept_for_review`: review queue variants
- `test_a_tool_with_no_craft_ticked_keeps_its_typed_name_for_review`: review queue variants
- `test_a_record_whose_text_now_matches_stays_in_the_queue_until_linked`: review queue variants
- `test_the_review_queue_lists_legacy_crafts_for_content_admins`: review queue variants
- `test_adopt_puts_a_legacy_craft_on_the_list`: review queue variants
- `test_categories_and_sub_categories`: category listing

`test_craft_master.py`

- `test_every_slug_is_unique_and_slug_shaped`: shape checks on a static file
- `test_every_state_is_a_state_union_territory_or_all_india`: shape checks on a static file
- `test_the_category_order_follows_the_file`: shape checks on a static file
- `test_seeded_ids_are_derived_from_slugs`: shape checks on a static file
- `test_names_that_differ_only_in_case_accents_ampersands_and_punctuation_normalise_alike`: matcher internals
- `test_the_fuzzy_score`: matcher internals
- `test_aliases_are_kept_once`: matcher internals
- `test_the_exact_and_alias_matchers_work_on_rows`: matcher internals
- `test_the_master_list_is_the_one_the_requirements_name`: same list check as test 1
- `test_every_shared_file_but_this_one_is_pinned`: meta check on the pin list

`test_craft_master_migration.py`

- `test_the_migration_seeds_every_row_of_the_file`: same as test 4

`test_craft_rename_conflict.py`

- `test_a_rename_that_does_not_collide_still_goes_through`: happy-path variants
- `test_renaming_a_craft_to_the_name_it_already_has_is_not_a_conflict`: happy-path variants

### Parametrize lists cut down

- `test_artisan_xlsx.py::test_a_row_that_produced_an_error_never_becomes_an_artisan`: 4 to 3 cases

### Kept

- `test_artisan_card.py`: KEEP 3: the shared card-code vectors both clients read; KEEP 1: a tag verifies only under its own key; KEEP 1: the card payload carries no personal data and never reads as an Aadhaar; KEEP 3: the card module is byte-identical in both portals; 7 of 12 tests kept
- `test_artisan_card_routes.py`: KEEP 1: the card JSON exposes the face and nothing more; KEEP 2: concurrent first reads issue one card; KEEP 5: resolve by QR and typed code; KEEP 1: forged tags, unknown codes and miss limits do not leak or enumerate; KEEP 1: only editors reissue; KEEP 2: the card PDFs export; KEEP 1: every route is off while the flag is off; 9 of 16 tests kept
- `test_artisan_duplicates_api.py`: KEEP 1: the check never returns an identifier and names the Aadhaar only when typed; KEEP 1: the check reads through the record read rule; KEEP 1: the check is rate limited; KEEP 3: old clients are never held; KEEP 5: hold and acknowledge; KEEP 2: an idempotent replay returns the stored answer; KEEP 1: queue, preview, merge, redirect and undo are admin only; 8 of 10 tests kept
- `test_artisan_duplicates_scoring.py`: KEEP 3: scoring against the shared vector file; KEEP 1: reasons and payloads never reveal the Aadhaar; KEEP 5: the scan finds pairs through blocks; 6 of 13 tests kept
- `test_artisan_form_contract.py`: KEEP 3: the refusal sentence matches every shared vector; KEEP 3: the old client shape is never refused; KEEP 3: both schemas bound the key; a review edit cannot carry it; KEEP 3: a create under the contract is refused without the dates or the answer, and lands with them; KEEP 2: an edit keeps a stored date and refuses clearing it; KEEP 3: the sibling portal carries the same contract; 9 of 19 tests kept
- `test_artisan_import.py`: KEEP 2: rows become artisans and participant rows; KEEP 2: a second upload adds no duplicate rows; KEEP 2: an existing artisan is linked and its stored values stand; KEEP 2: duplicate Aadhaar rows and unique-constraint races; KEEP 2: an unknown craft is refused and no craft is created; KEEP 1: imported artisans are created pending; KEEP 2: the ledger row is written first and balances every row; KEEP 1: the workbook is never stored and the ledger masks problems; KEEP 1: a masked Pehchan number is refused; 14 of 28 tests kept
- `test_artisan_merge.py`: KEEP 2: merge moves every row and undo restores, keeping later edits; KEEP 2: the card moves with the merge and back on undo; KEEP 2: undo refusals, blockers, stale writes and bad choices are refused; 7 of 8 tests kept
- `test_artisan_merge_registry.py`: KEEP 2: every reference to an artisan is in the merge registry; 3 of 4 tests kept
- `test_artisan_xlsx.py`: KEEP 2: the pro forma round-trips and moved columns are still found; KEEP 2: a missing name column or unreadable required cell imports nothing for it; KEEP 2: off-list states are refused and the row cap holds; KEEP 1: Aadhaar checksum, masking and masked uploads; KEEP 2: an error row never becomes an artisan and the counts agree; 12 of 37 tests kept
- `test_craft_catalogue_api.py`: KEEP 2: the matcher never creates a craft; KEEP 3: the catalogue response and its etag; KEEP 1: only a content admin sees inactive crafts and deletes, never one in use; KEEP 2: a new craft is written and bumps the version; KEEP 2: merge moves every reference; 6 of 13 tests kept
- `test_craft_master.py`: KEEP 2: the seeded list and every curated decision name real crafts; KEEP 3: off-list states are refused with the agreed error body; KEEP 3: the shared craft file is pinned and identical in both portals; 6 of 16 tests kept
- `test_craft_master_migration.py`: KEEP 2: the migration is generated, keeps every existing craft and lands the list; 3 of 4 tests kept
- `test_craft_rename_conflict.py`: KEEP 2: a rename onto an existing name is refused; 1 of 3 tests kept

## Cross-portal identity, search, cards, codes, feeds and field voices

14 files and 235 tests before; 14 files and 101 tests after.

### Deleted tests

`test_cross_portal_cards.py`

- `test_an_f_card_resolves_through_an_existing_link_with_no_network_call`: resolve and reissue variants
- `test_a_peer_answer_for_an_artisan_linked_here_is_found_and_the_code_is_kept`: resolve and reissue variants
- `test_the_peer_saying_nothing_is_the_one_404`: resolve and reissue variants
- `test_reissue_pushes_the_new_code_and_a_failed_push_is_resent_on_refresh`: resolve and reissue variants

`test_cross_portal_codes.py`

- `test_craft_codes_are_unique_and_slug_shaped`: code file shape checks
- `test_no_spelling_is_claimed_by_two_crafts`: code file shape checks
- `test_question_codes_are_unique_and_one_per_section_and_wording`: code file shape checks
- `test_every_question_this_portal_seeds_from_has_a_code`: code file shape checks
- `test_folding_examples`: code file shape checks
- `test_a_new_craft_with_a_shared_spelling_gets_its_code_and_the_code_row`: mapping and stamping variants
- `test_an_admin_spelling_resolves_and_an_unknown_one_does_not`: mapping and stamping variants
- `test_mapping_remembers_the_spelling_and_maps_its_twins`: mapping and stamping variants
- `test_every_fourth_workshop_question_has_a_code_after_reconcile`: mapping and stamping variants
- `test_a_new_crafts_code_is_set_after_its_provenance_stamp`: mapping and stamping variants
- `test_every_craft_minted_by_name_gets_a_code`: mapping and stamping variants
- `test_question_writes_reconcile_or_stamp_the_code`: mapping and stamping variants
- `test_every_public_site_craft_slug_is_a_shared_code`: mapping and stamping variants
- `test_every_craft_a_remembered_spelling_maps_gets_its_own_audit_entry`: mapping and stamping variants
- `test_mapping_reports_each_changed_craft_as_it_was_before`: mapping and stamping variants

`test_cross_portal_craft_feed.py`

- `test_this_portal_names_itself`: gate and shape variants
- `test_the_gate_needs_the_switch_and_a_long_token_and_nothing_else`: gate and shape variants
- `test_the_identity_or_search_switch_does_not_open_the_feed`: gate and shape variants
- `test_the_route_is_published_as_a_get`: gate and shape variants
- `test_every_status_is_sent_and_a_merge_only_names_a_target_in_the_feed`: gate and shape variants
- `test_a_reference_outside_the_feed_is_sent_as_null`: gate and shape variants
- `test_aliases_are_the_stored_strings_not_normalised`: gate and shape variants
- `test_every_time_carries_a_zone`: gate and shape variants
- `test_an_unknown_portal_is_refused`: gate and shape variants
- `test_off_answers_404_through_the_app`: variants over the whole app
- `test_a_missing_or_wrong_bearer_or_nonce_is_401_through_the_app`: variants over the whole app
- `test_the_answer_is_signed_the_way_kalavigyan_checks_it`: variants over the whole app
- `test_the_feed_needs_neither_the_identity_switch_nor_the_aadhaar_key`: variants over the whole app
- `test_the_whole_feed_is_one_kalavigyan_accepts`: variants over the whole app
- `test_every_status_is_in_the_feed_and_a_merge_target_is_too`: variants over the whole app
- `test_a_craft_is_sent_with_its_own_columns_and_raw_aliases`: variants over the whole app
- `test_categories_codes_and_spellings_are_all_sent`: variants over the whole app

`test_cross_portal_duplicates.py`

- `test_the_scan_skips_a_decided_artisan_and_a_restart_does_not_ask_again`: scan and refresh variants
- `test_link_marks_the_pair_linked_through_the_link_service`: scan and refresh variants
- `test_refresh_follows_a_field_repository_merge`: scan and refresh variants

`test_cross_portal_field_voices.py`

- `test_paging_is_stable_in_both_views_and_the_digest_matches`: paging stability detail

`test_cross_portal_identity.py`

- `test_no_match_is_said_as_none`: allowed paths and fallback wording
- `test_link_re_derives_the_match_from_the_stored_numbers`: allowed paths and fallback wording
- `test_link_sends_the_stored_fingerprint_when_the_number_is_not_kept`: allowed paths and fallback wording
- `test_link_sends_the_stored_fingerprint_as_the_code`: allowed paths and fallback wording
- `test_an_unacknowledged_link_is_re_sent_by_the_next_refresh`: allowed paths and fallback wording
- `test_a_refresh_whose_resent_link_is_refused_drops_ours`: allowed paths and fallback wording
- `test_refresh_runs_the_ordinary_edits_helpers`: allowed paths and fallback wording
- `test_the_clients_fall_back_to_the_servers_words`: allowed paths and fallback wording
- `test_the_config_defaults_to_off`: allowed paths and fallback wording

`test_cross_portal_search_caller.py`

- `test_remote_items_merge_after_local_on_a_tie`: merge order and parameter details
- `test_the_peer_is_reported_available_whatever_the_scope`: merge order and parameter details
- `test_workshop_ids_are_local_so_the_peer_is_filtered_out`: merge order and parameter details
- `test_a_craft_is_sent_as_its_shared_code`: merge order and parameter details
- `test_search_needs_its_own_switch_not_the_identity_one`: merge order and parameter details
- `test_remote_record_maps_404_and_503`: merge order and parameter details
- `test_parse_types_keeps_vocabulary_order`: merge order and parameter details
- `test_the_default_sort_is_relevance_and_is_not_sent_to_the_peer`: merge order and parameter details
- `test_a_chosen_sort_reaches_the_local_query_and_the_peer`: merge order and parameter details

`test_cross_portal_search_peer.py`

- `test_a_typeless_page_moves_every_group_on_and_keeps_its_total`: paging and sort details
- `test_a_record_is_a_read_only_card_or_404`: paging and sort details
- `test_a_sorted_peer_page_continues_the_same_name_order`: paging and sort details
- `test_an_unknown_sort_is_a_signed_422`: paging and sort details

`test_failed_job_supersede_db.py`

- `test_an_insights_retry_reuses_the_failed_row`: per-job-type variants
- `test_an_isolation_retry_reuses_the_failed_row`: per-job-type variants
- `test_a_questionnaire_retry_reuses_the_failed_row`: per-job-type variants
- `test_a_completion_clears_a_failure_left_by_an_older_path`: per-job-type variants
- `test_failed_lists_and_counts_leave_out_superseded_failures`: per-job-type variants

`test_field_voices_parity.py`

- `test_the_consent_purpose_enum_has_publication`: adapter and enum meta checks
- `test_the_portal_adapter_offers_the_whole_interface`: adapter and enum meta checks
- `test_the_package_reaches_the_portal_only_through_its_adapter`: adapter and enum meta checks

`test_field_voices_portal_units.py`

- `test_portraits_events_covers_mood_boards_and_logos_are_listed`: placement and credit details
- `test_the_designers_photograph_credits_the_workshops_designers`: placement and credit details
- `test_a_participant_photo_is_credited_to_its_artisan`: placement and credit details
- `test_a_prototype_photo_carries_its_row_its_prototype_and_its_artisan_through_the_participant`: placement and credit details
- `test_an_iteration_points_at_its_prototype`: placement and credit details
- `test_a_typed_transcript_rides_with_its_recording_only_in_the_transcript_stream`: placement and credit details
- `test_a_survey_voice_note_and_the_closing_video_are_listed`: placement and credit details
- `test_media_inside_rich_text_is_listed`: placement and credit details
- `test_designer_defined_values_are_listed_placements_named_by_their_stage`: placement and credit details

`test_field_voices_units.py`

- `test_the_vectors_name_only_the_legal_floor_kinds`: scrub and digest helpers
- `test_a_label_counts_what_it_scrubbed_and_names_what_it_nulled`: scrub and digest helpers
- `test_the_scrub_patterns_are_kalavigyans_in_its_order`: scrub and digest helpers
- `test_scrubbing_drops_nul_characters`: scrub and digest helpers
- `test_replacement_counts_are_a_list_because_their_kinds_are_never_sent_keys`: scrub and digest helpers
- `test_revision_is_the_sha256_of_the_sorted_compact_item_without_the_volatile_fields`: scrub and digest helpers
- `test_digest_is_one_sorted_line_per_live_item`: scrub and digest helpers
- `test_a_cursor_is_signed_base64url_json_and_round_trips`: scrub and digest helpers
- `test_views`: scrub and digest helpers
- `test_a_live_change_is_the_payload_with_its_stamp_and_a_gone_change_is_a_tombstone`: scrub and digest helpers
- `test_a_transcript_page_holds_at_most_twenty_changes`: page and rate details
- `test_a_transcript_page_stops_before_its_byte_budget_but_holds_one_change`: page and rate details
- `test_an_image_page_holds_a_hundred_and_signs_each_url`: page and rate details
- `test_a_page_echoes_its_stream_view_and_cursor_and_names_the_next`: page and rate details
- `test_the_rate_window_admits_six_hundred_calls_in_ten_minutes`: page and rate details
- `test_the_presigned_url_expires_half_a_window_after_its_reuse_ends`: page and rate details
- `test_the_copy_key_is_the_one_naming_exception`: copy helpers
- `test_a_copy_key_names_nothing_but_its_own_sha256`: copy helpers
- `test_a_transparent_source_stays_png_without_text_chunks`: copy helpers
- `test_an_opaque_png_becomes_a_jpeg`: copy helpers
- `test_the_copier_stores_once_per_original_and_stops_at_its_budget`: copy helpers
- `test_copy_of_names_the_original_and_its_content`: copy helpers
- `test_images_with_the_same_verified_content_are_one_item_under_the_earliest`: copy helpers
- `test_language_tags`: transcript, placement and credit details
- `test_a_long_turn_is_cut_at_sentence_ends`: transcript, placement and credit details
- `test_turns_become_segments_with_their_sources_times_and_scrubbing`: transcript, placement and credit details
- `test_a_markdown_transcript_has_lettered_speakers_and_untimed_segments`: transcript, placement and credit details
- `test_a_typed_transcript_is_plain_paragraphs_without_speakers`: transcript, placement and credit details
- `test_village_and_place_names_stay_in_the_text_and_the_titles_while_numbers_go`: transcript, placement and credit details
- `test_whole_session_takes_dictation_and_consent_clips_are_listed`: transcript, placement and credit details
- `test_crafts_follow_merges_and_take_the_first_tier_that_has_any`: transcript, placement and credit details
- `test_image_placements_and_the_never_rules`: transcript, placement and credit details
- `test_an_image_filed_on_a_person_a_session_or_a_workshop_is_placed_there`: transcript, placement and credit details
- `test_an_image_on_an_artisan_or_a_participant_field_is_marked_artisan_linked_whatever_else_it_links_to`: transcript, placement and credit details
- `test_a_portrait_comes_across_credited_to_the_person_it_is_filed_on`: transcript, placement and credit details
- `test_a_designers_profile_photo_comes_across_credited_to_the_designer`: transcript, placement and credit details
- `test_image_people_come_from_the_records_and_stage_rows`: transcript, placement and credit details
- `test_a_person_is_credited_by_the_name_the_portal_records`: transcript, placement and credit details
- `test_designers_are_only_a_designer_portal_kind`: transcript, placement and credit details
- `test_an_unknown_district_is_sent_as_null`: transcript, placement and credit details
- `test_moments_keep_their_offset_and_days_are_india_days`: transcript, placement and credit details
- `test_the_ledger_writes_only_what_changed`: transcript, placement and credit details
- `test_a_changed_subject_set_alone_rewrites_the_subjects_and_not_the_stamp`: transcript, placement and credit details
- `test_terraform_grants_the_api_key_put_get_and_delete_on_the_copy_prefix_only`: source-text check of Terraform
- `test_stamps_carry_microseconds`: stamp and naming details
- `test_this_portal_names_itself`: stamp and naming details

`test_queue_election.py`

- `test_the_lock_file_records_the_holding_pid`: lock file details
- `test_the_default_path_is_host_wide_and_not_per_directory`: lock file details
- `test_the_worker_drains_when_it_wins`: lock file details
- `test_the_worker_survives_a_lock_object_with_no_close`: lock file details
- `test_both_entry_points_import_the_shared_helper`: source sweeps
- `test_neither_entry_point_keeps_a_private_copy`: source sweeps
- `test_the_web_process_only_asks_when_the_flag_is_on`: flag and wiring details
- `test_the_flag_now_defaults_off`: flag and wiring details
- `test_the_election_is_awaitable_from_neither_side`: flag and wiring details

### Parametrize lists cut down

- `test_cross_portal_search_caller.py::test_an_unknown_sort_is_422_and_nothing_is_asked`: 7 to 3 cases

### Kept

- `test_cross_portal_cards.py`: KEEP 1: unlinked artisans ask for consent; an unreachable peer links nothing; bad cards are refused; 4 of 8 tests kept
- `test_cross_portal_codes.py`: KEEP 2: SQL folding matches Python and the migration seeds exactly the file, additively; KEEP 2: mapping never writes a shared spelling and reconcile is exact; KEEP 3: the sibling carries the same codes and implementation; KEEP 2: admin mappings are audited; 7 of 22 tests kept
- `test_cross_portal_craft_feed.py`: KEEP 1: the craft feed is off by default, needs its bearer and nonce, signs per the shared vector and keeps its contract; KEEP 1: each call is logged; 5 of 22 tests kept
- `test_cross_portal_duplicates.py`: KEEP 2: the scan stores only remote ids and merges never break links; 3 of 6 tests kept
- `test_cross_portal_field_voices.py`: KEEP 1: field voices publishes only scrubbed, consented material and withdraws it at the next read; 13 of 14 tests kept
- `test_cross_portal_identity.py`: KEEP 1: identity lookup is off without secrets, needs agreement, sends codes never numbers, refuses strangers; KEEP 1: refresh copies only identity fields, holds Pehchan, is limited, logged and signed; KEEP 3: the shared module is byte-identical; KEEP 1: refresh without edit access fills only empty fields, and without contribute is refused; 17 of 26 tests kept
- `test_cross_portal_search_caller.py`: KEEP 1: search never calls the peer for the wrong role or scope and trusts only signed answers; KEEP 3: the shared vocabulary matches the contract; KEEP 3: an unknown sort is a 422; 6 of 15 tests kept
- `test_cross_portal_search_peer.py`: KEEP 1: peer search is gated, signed, shareable-only, honours withdrawals, logs no query and is rate limited; 8 of 12 tests kept
- `test_failed_job_supersede_db.py`: KEEP 2: retries reuse the failed row and keep the parts already paid for; KEEP 2: the cleanup script removes only superseded failures; 3 of 8 tests kept
- `test_field_voices_parity.py`: KEEP 3: every shared field voices file and model matches in both portals; 4 of 7 tests kept
- `test_field_voices_portal_units.py`: KEEP 1: every legal-floor field is never placed; KEEP 3: the typed transcripts and never-fields are the contract's; 2 of 11 tests kept
- `test_field_voices_units.py`: KEEP 1: transcripts and labels are scrubbed per the shared vectors and never-sent keys are refused everywhere; KEEP 1: forged or foreign cursors are refused; KEEP 1: neutral copies carry no metadata and oversized sources are not listed; KEEP 1: identity answers and documents are scrubbed or withheld; KEEP 1: the directory reads nothing finer than a district and no date of birth; KEEP 1: tombstones are never turned live and deleted records' images go; KEEP 1: the gates are off by default and answers are signed; 22 of 68 tests kept
- `test_merge_undo_after_survivor_unlink.py`: KEEP 6: failing-first proofs kept in failing_first.json; 2 of 2 tests kept
- `test_queue_election.py`: KEEP 2: exactly one worker drains the queue and always releases the lock; 5 of 14 tests kept

## Search, datasets, mail, notifications, feedback and maps

33 files and 393 tests before; 29 files and 127 tests after.

### Deleted files

- `test_district_lineage.py`: district outline borrowing for the map (14 tests)
- `test_geography_anchor_scope.py`: anchor query wiring (2 tests)
- `test_map_children.py`: map dropdown composition (8 tests)
- `test_map_coverage_metric.py`: metric name parsing (2 tests)

### Deleted tests

`test_address_districts.py`

- `test_every_state_and_union_territory_has_districts`: district list shape and resolution variants
- `test_every_district_maps_to_exactly_one_state`: district list shape and resolution variants
- `test_districts_are_sorted_and_title_case_fixed_points`: district list shape and resolution variants
- `test_amendments_agree_with_the_list`: district list shape and resolution variants
- `test_every_alias_points_at_a_real_district_of_its_state`: district list shape and resolution variants
- `test_geocoder_spellings_reconcile`: district list shape and resolution variants
- `test_geocoder_silence_is_not_an_error`: district list shape and resolution variants
- `test_a_name_shared_by_two_states_resolves_per_state`: district list shape and resolution variants
- `test_wrong_state_error_lists_every_state_that_has_the_district`: district list shape and resolution variants
- `test_a_state_alias_still_scopes_the_district`: district list shape and resolution variants
- `test_unknown_district_names_the_list_vintage`: district list shape and resolution variants
- `test_blank_district_is_accepted_here`: district list shape and resolution variants
- `test_reference_payload_carries_the_districts_and_their_provenance`: district list shape and resolution variants
- `test_reference_payload_stays_small_enough_for_a_field_connection`: district list shape and resolution variants
- `test_balotra_is_present`: district list shape and resolution variants

`test_boundary_assets.py`

- `test_the_web_payload_decodes_to_the_polyline_count_the_manifest_claims`: map asset shape checks
- `test_the_android_binary_decodes_to_the_same_polylines`: map asset shape checks
- `test_every_point_is_inside_the_national_bounds`: map asset shape checks
- `test_every_asset_declares_the_outlines_bounds`: map asset shape checks
- `test_the_state_layer_is_much_smaller_than_the_district_layer`: map asset shape checks
- `test_kashmir_has_border_coverage`: map asset shape checks
- `test_the_manifest_records_its_sources_and_its_gap`: map asset shape checks

`test_coverage_shapes.py`

- `test_the_shapes_file_decodes`: shape file checks
- `test_every_check_the_build_runs_still_passes`: shape file checks
- `test_codes_match_the_register`: shape file checks
- `test_the_shapes_stay_small_and_versioned`: shape file checks

`test_dataset_api.py`

- `test_an_ordinary_session_token_still_works_everywhere`: allowed paths
- `test_a_live_token_survives_a_pending_row_and_a_missing_one`: allowed paths
- `test_the_break_glass_master_keeps_a_token_a_barred_row_would_refuse`: allowed paths
- `test_a_master_admin_with_a_suspended_row_can_still_mint`: allowed paths
- `test_the_token_route_is_not_swallowed_as_a_dataset_name`: route matching details
- `test_the_suffixed_routes_are_not_read_as_dataset_names`: route matching details
- `test_an_unknown_dataset_is_a_404_that_lists_the_real_ones`: route matching details
- `test_no_filters_means_no_predicate`: filter clause details
- `test_every_filter_composes_under_and`: filter clause details
- `test_the_workshops_table_filters_on_its_own_primary_key`: filter clause details
- `test_artisans_use_the_shared_three_way_reachability_clause`: filter clause details
- `test_crafts_reach_a_workshop_by_column_or_by_the_join_table`: filter clause details
- `test_an_unassigned_craft_must_be_unlinked_by_BOTH_readings`: filter clause details
- `test_unassigned_only_against_the_workshops_table_matches_nothing`: filter clause details
- `test_unassigned_widens_the_other_tables_to_null_workshops`: filter clause details
- `test_tools_reach_a_workshop_through_their_linked_artisans_too`: filter clause details
- `test_the_stream_stops_on_a_short_batch_without_an_extra_query`: stream and column details
- `test_the_stream_preserves_the_callers_filter_alongside_the_cursor`: stream and column details
- `test_csv_columns_come_from_the_shared_field_registry`: stream and column details
- `test_every_dataset_loads_the_relations_its_csv_columns_read`: stream and column details
- `test_the_relation_map_covers_every_dataset_with_a_csv_form`: stream and column details
- `test_the_craft_workshops_column_actually_renders_a_title`: stream and column details
- `test_the_advertised_columns_match_the_registry_for_every_dataset`: stream and column details
- `test_process_media_is_resolved_by_tag_not_by_an_absent_relation`: stream and column details
- `test_a_dataset_the_registry_does_not_describe_has_no_csv_form`: stream and column details

`test_dataset_token_budget.py`

- `test_a_correct_password_costs_nothing_however_often_it_is_used`: not-charged paths
- `test_a_valid_credential_that_is_simply_not_an_admin_is_refunded`: not-charged paths
- `test_an_unknown_address_spends_nobody_s_budget`: not-charged paths

`test_email_outbox.py`

- `test_a_review_notice_goes_to_each_designer_who_has_not_opted_out`: notice routing and display details
- `test_an_administrator_who_only_created_the_workshop_is_not_a_designer`: notice routing and display details
- `test_a_notice_failure_never_reaches_the_inspector`: notice routing and display details
- `test_every_designer_gets_the_notice_in_app_even_with_mail_off`: notice routing and display details
- `test_a_password_notice_lands_in_app_once`: notice routing and display details
- `test_notify_keeps_only_app_paths_and_clips_long_text`: notice routing and display details
- `test_notify_reads_an_account_id_and_skips_one_that_does_not_exist`: notice routing and display details
- `test_the_serialized_notice_says_read_in_words`: notice routing and display details
- `test_a_real_address_is_still_sent`: notice routing and display details
- `test_a_skipped_row_reads_as_failed_with_its_reason_on_a_status_screen`: notice routing and display details

`test_feedback_reports.py`

- `test_the_vocabulary_is_served_with_labels_and_in_order`: vocabulary, counts and display details
- `test_an_unanswered_optional_list_is_stored_as_NULL_not_as_an_empty_string`: vocabulary, counts and display details
- `test_a_captured_field_the_client_could_not_determine_is_NULL_too`: vocabulary, counts and display details
- `test_a_misspelled_filter_is_refused_rather_than_returning_an_empty_page`: vocabulary, counts and display details
- `test_the_open_count_is_over_the_whole_table_not_the_filtered_page`: vocabulary, counts and display details
- `test_every_report_carries_the_servers_own_words_for_its_stored_values`: vocabulary, counts and display details
- `test_a_value_from_a_retired_category_still_prints_rather_than_raising`: vocabulary, counts and display details
- `test_acknowledging_stamps_a_NAME_as_well_as_a_time`: vocabulary, counts and display details
- `test_acknowledging_without_a_note_is_allowed`: vocabulary, counts and display details
- `test_resolving_without_a_note_is_REFUSED`: vocabulary, counts and display details
- `test_resolving_straight_from_submitted_also_records_that_it_was_read`: vocabulary, counts and display details
- `test_both_feedback_tables_are_downloadable_and_have_a_csv_form`: vocabulary, counts and display details
- `test_the_export_prints_labels_and_names_the_people_who_answered`: vocabulary, counts and display details
- `test_an_actor_whose_account_was_deleted_prints_empty_beside_a_populated_timestamp`: vocabulary, counts and display details

`test_geography.py`

- `test_every_state_the_validator_accepts_has_a_seat`: seat table and map placement details
- `test_the_seat_table_invents_no_states`: seat table and map placement details
- `test_every_seat_is_inside_india`: seat table and map placement details
- `test_seats_are_reachable_through_any_spelling_the_validator_accepts`: seat table and map placement details
- `test_haryana_punjab_and_chandigarh_share_one_seat_deliberately`: seat table and map placement details
- `test_every_atlas_anchor_names_a_district_the_validator_knows`: seat table and map placement details
- `test_the_atlas_seeds_the_districts_it_names`: seat table and map placement details
- `test_a_district_with_no_pin_falls_back_to_its_learned_anchor`: seat table and map placement details
- `test_an_unanchored_district_is_drawn_at_the_state_seat_and_says_so`: seat table and map placement details
- `test_a_state_with_no_district_still_places`: seat table and map placement details
- `test_the_atlas_path_keeps_its_own_precision`: seat table and map placement details
- `test_the_state_level_drops_the_district_from_the_key`: seat table and map placement details
- `test_the_state_level_falls_back_to_the_seat_without_a_coordinate`: seat table and map placement details
- `test_the_nation_level_folds_everything_into_one_key`: seat table and map placement details
- `test_the_nation_level_needs_something_to_stand_on`: seat table and map placement details
- `test_the_level_parameter_defaults_rather_than_failing`: seat table and map placement details
- `test_the_state_is_part_of_every_district_key`: seat table and map placement details
- `test_every_stated_key_round_trips`: seat table and map placement details
- `test_a_key_that_is_not_a_stated_key_parses_to_nothing`: seat table and map placement details
- `test_the_weighted_mean_follows_the_record_counts`: seat table and map placement details
- `test_address_completeness_counts_what_a_researcher_can_act_on`: seat table and map placement details

`test_lgd_register.py`

- `test_pending_entries_are_few_and_say_why`: register details
- `test_names_equal_the_canonical_names`: register details
- `test_list_version_matches_the_district_list`: register details
- `test_well_known_codes`: register details

`test_lgd_resolve.py`

- `test_register_aliases_resolve`: resolution variants
- `test_canonical_text_is_canonical`: resolution variants
- `test_a_geo_alias_row_wins_over_state_only_and_unmatched`: resolution variants
- `test_place_atlas_is_the_last_resort`: resolution variants
- `test_lineage_districts_report_their_parent_and_delhi_its_state`: resolution variants
- `test_a_pending_district_resolves_to_its_state_and_says_so`: resolution variants

`test_mailer.py`

- `test_mail_is_on_exactly_when_a_from_address_is_set`: configuration and wording details
- `test_the_request_carries_both_parts_the_sender_and_the_reply_to`: configuration and wording details
- `test_no_reply_to_and_no_configuration_set_when_unset`: configuration and wording details
- `test_moments_are_written_in_india_standard_time`: configuration and wording details
- `test_the_ministry_pack_digest_names_each_scheme_and_links_the_page`: configuration and wording details
- `test_real_addresses_are_not_reserved`: configuration and wording details

`test_map_coverage.py`

- `test_counts_per_unit_for_each_bucket`: map counting, filter and peer details
- `test_units_are_sparse`: map counting, filter and peer details
- `test_state_level_rolls_districts_up`: map counting, filter and peer details
- `test_markers_use_the_pin_then_the_centroid`: map counting, filter and peer details
- `test_scheme_filter_narrows_design_workshops_and_leaves_field_records_out`: map counting, filter and peer details
- `test_craft_filter`: map counting, filter and peer details
- `test_craft_name_reaches_its_code_through_an_admin_spelling`: map counting, filter and peer details
- `test_financial_year_turns_at_midnight_ist_on_1_april`: map counting, filter and peer details
- `test_plan_year_is_the_financial_year`: map counting, filter and peer details
- `test_state_filter_and_officer_scope`: map counting, filter and peer details
- `test_parse_filters_refuses_nonsense_and_accepts_comma_joined`: map counting, filter and peer details
- `test_crafts_never_documented_excludes_a_code_documented_in_any_bucket`: map counting, filter and peer details
- `test_districts_without_workshop_is_795_minus_covered`: map counting, filter and peer details
- `test_truncated_and_markers_truncated_flags`: map counting, filter and peer details
- `test_unmatched_spellings_are_counted_and_sampled_for_admins_only`: map counting, filter and peer details
- `test_peer_ok_is_a_separate_row_never_summed`: map counting, filter and peer details
- `test_peer_list_version_mismatch_drops_unknown_units`: map counting, filter and peer details
- `test_peer_crafts_count_only_inside_the_fold_scope`: map counting, filter and peer details
- `test_peer_href_carries_the_unit_and_filters`: map counting, filter and peer details
- `test_unit_records_pages_each_bucket`: map counting, filter and peer details
- `test_unit_records_route`: map counting, filter and peer details

`test_map_crafts.py`

- `test_the_dry_run_equals_the_curated_table`: curated table and report details
- `test_free_text_follows_the_same_decisions`: curated table and report details
- `test_the_report_has_the_agreed_columns`: curated table and report details

`test_map_narrowing.py`

- `test_a_state_key_at_state_level_covers_every_district`: map narrowing variants
- `test_a_state_key_at_district_level_covers_only_the_districtless`: map narrowing variants
- `test_a_district_that_does_not_resolve_lands_on_the_state_pin`: map narrowing variants
- `test_a_legacy_spelling_in_the_column_still_matches_its_canonical_key`: map narrowing variants
- `test_the_pair_is_matched_as_a_pair`: map narrowing variants
- `test_the_nation_pin_claims_every_resolvable_state`: map narrowing variants
- `test_the_nation_pins_atlas_branch_is_not_dead`: map narrowing variants
- `test_the_atlas_branch_still_narrows_by_state_and_district`: map narrowing variants
- `test_a_state_pin_at_district_level_admits_only_places_with_no_district`: map narrowing variants

`test_map_point_keys.py`

- `test_a_point_key_survives_being_a_url_path_segment`: key encoding details
- `test_every_stated_key_the_map_can_emit_parses_back`: key encoding details
- `test_the_cluster_size_is_part_of_the_capture_key`: key encoding details

`test_map_points_folding.py`

- `test_a_stated_address_beats_the_place_text`: folding precedence details
- `test_the_place_text_is_the_fallback_and_says_so`: folding precedence details
- `test_a_location_with_no_state_falls_through_to_the_place_text`: folding precedence details
- `test_a_subject_pin_beats_the_district_anchor`: folding precedence details
- `test_a_pin_with_no_administrative_name_is_still_placed`: folding precedence details
- `test_the_pin_rung_is_only_reached_after_the_named_ones`: folding precedence details
- `test_half_a_pin_does_not_reach_the_pin_rung`: folding precedence details
- `test_the_pin_rung_clusters_at_the_radius_it_is_given`: folding precedence details
- `test_a_nameless_pin_folds_into_the_nation_pin_at_nation_level`: folding precedence details
- `test_counts_and_totals_fold_per_bucket`: folding precedence details
- `test_the_position_is_the_weighted_mean_of_what_folded_in`: folding precedence details
- `test_grouping_to_a_district_keeps_the_finer_names`: folding precedence details
- `test_pinned_records_are_counted_separately_from_looked_up_ones`: folding precedence details
- `test_unplaced_is_ordered_busiest_first`: folding precedence details
- `test_a_zero_count_group_is_ignored_entirely`: folding precedence details
- `test_media_groups_carry_no_place_and_still_fold`: folding precedence details
- `test_the_state_level_folds_two_districts_into_one_point`: folding precedence details
- `test_the_nation_level_folds_two_states_into_one_point`: folding precedence details
- `test_an_unanchored_district_is_drawn_at_its_state_seat`: folding precedence details

`test_notifications_api.py`

- `test_pages_follow_the_last_id_shown`: paging and marking variants
- `test_notices_written_in_the_same_instant_page_by_id`: paging and marking variants
- `test_marking_one_read_is_idempotent_and_keeps_the_first_moment`: paging and marking variants
- `test_a_batch_marks_the_named_ones_and_all_marks_the_rest`: paging and marking variants
- `test_the_digest_switch_reads_and_saves`: paging and marking variants

`test_notify_delivery_db.py`

- `test_designers_officials_and_access_hear_what_happened`: audience routing

`test_notify_delivery_review_db.py`

- `test_requests_badges_and_hand_in_audience`: audience and badge details
- `test_received_for_keeps_the_newest_line_and_the_earliest_opening`: audience and badge details

`test_notify_mailer.py`

- `test_every_new_notice_renders`: notice wording and rendering
- `test_the_notices_say_the_specific_thing`: notice wording and rendering
- `test_a_sanction_link_names_the_order`: notice wording and rendering
- `test_the_digest_boundary_is_nine_in_the_morning_india_time`: notice wording and rendering
- `test_hand_in_modes_and_status_words`: notice wording and rendering

`test_place_atlas.py`

- `test_town_wins_over_the_state_beside_it`: place resolution variants
- `test_a_bare_state_stays_a_bare_state`: place resolution variants
- `test_a_state_is_consumed_but_a_town_beside_it_still_resolves`: place resolution variants
- `test_the_spellings_one_place_arrived_under_all_agree`: place resolution variants
- `test_a_pincode_digit_that_fell_into_the_state_name`: place resolution variants
- `test_akola_is_the_rajasthan_one`: place resolution variants
- `test_a_town_inside_a_long_postal_address`: place resolution variants

`test_search_embeddings.py`

- `test_no_vector_column_means_text_mode`: embedding mechanics
- `test_the_wrong_shape_is_refused`: embedding mechanics
- `test_embed_pending_skips_unchanged_documents`: embedding mechanics
- `test_hybrid_mode_ranks_by_meaning`: embedding mechanics
- `test_the_query_embedding_is_cached`: embedding mechanics
- `test_vector_literal_is_pgvector_text`: embedding mechanics

`test_search_index_builders.py`

- `test_every_type_builds_a_document`: document building details
- `test_shareable_follows_the_artisan_link`: document building details
- `test_stage_text_joins_the_design_workshop_document`: document building details
- `test_clusters_merge_spellings_from_plan_and_workshop`: document building details
- `test_open_paths_are_stable`: document building details
- `test_a_transcriptless_file_has_no_transcript_document`: document building details
- `test_the_body_is_capped`: document building details
- `test_a_file_takes_the_artisans_of_the_record_it_hangs_off`: document building details

`test_search_merge_links.py`

- `test_the_same_artisan_in_both_portals_is_one_result_with_also_in`: merge and ordering details
- `test_transcript_items_carry_their_moment_and_kind`: merge and ordering details
- `test_the_peer_may_send_the_moment_and_kind`: merge and ordering details
- `test_query_terms_drop_single_letters`: merge and ordering details
- `test_no_moment_lookup_without_items`: merge and ordering details
- `test_a_name_sort_interleaves_both_portals_with_ties_local_first`: merge and ordering details
- `test_a_recorded_sort_puts_undated_records_last_in_either_direction`: merge and ordering details
- `test_relevance_keeps_the_fused_rank_order`: merge and ordering details
- `test_build_sql_orders_the_whole_match_set_by_each_key`: merge and ordering details
- `test_a_sorted_query_keeps_vector_hits_in_the_ordered_set`: merge and ordering details
- `test_the_default_sort_builds_the_relevance_query_unchanged`: merge and ordering details

`test_search_triggers.py`

- `test_insert_and_update_enqueue_the_record`: enqueue variants
- `test_a_stage_change_enqueues_its_workshop`: enqueue variants
- `test_a_plan_row_enqueues_its_cluster_by_key`: enqueue variants
- `test_reindex_all_queues_one_type`: enqueue variants
- `test_compaction_keeps_one_row_per_record`: enqueue variants
- `test_a_file_on_a_product_follows_the_products_artisan`: enqueue variants
- `test_an_interview_artisan_link_enqueues_its_interview`: enqueue variants
- `test_a_tool_reaches_a_workshop_through_its_linked_artisan`: enqueue variants

`test_search_unified.py`

- `test_a_typo_finds_the_word_through_trigram`: ranking and paging variants
- `test_a_devanagari_token_matches_through_simple`: ranking and paging variants
- `test_an_english_stem_matches`: ranking and paging variants
- `test_snippets_are_plain_text_with_highlight_ranges`: ranking and paging variants
- `test_groups_come_in_vocabulary_order_with_totals`: ranking and paging variants
- `test_limit_caps_each_group_and_type_pages`: ranking and paging variants
- `test_the_all_view_answers_every_group_with_readable_items`: ranking and paging variants
- `test_filters_narrow_the_result`: ranking and paging variants
- `test_a_professor_sees_every_workshop`: ranking and paging variants
- `test_a_workshop_filter_finds_a_tool_through_its_linked_artisan`: ranking and paging variants
- `test_a_suggestion_carries_its_own_result_count`: ranking and paging variants
- `test_a_name_sort_orders_every_match_and_pages_without_gaps`: ranking and paging variants
- `test_a_recorded_sort_pages_the_same_order_as_the_index_dates`: ranking and paging variants
- `test_a_sorted_all_view_keeps_the_relevance_totals`: ranking and paging variants

`test_shared_map_files.py`

- `test_the_web_and_android_read_one_parity_fixture`: fixture and symbol checks
- `test_the_district_polygons_are_present_and_framed_like_the_outline`: fixture and symbol checks
- `test_the_shared_kotlin_names_no_portal_specific_symbol`: fixture and symbol checks

### Parametrize lists cut down

- `test_email_outbox.py::test_a_reserved_address_is_skipped_not_sent_and_not_logged`: 5 to 3 cases
- `test_mailer.py::test_a_refusal_is_classified_for_the_retry_rule`: 5 to 3 cases
- `test_mailer.py::test_reserved_addresses_are_recognised`: 14 to 3 cases

### Kept

- `test_address_districts.py`: KEEP 3: unreconcilable, dissolved, wrong-state and stateless districts are refused rather than stored as free text; KEEP 3: the bundled Android address reference is the served one; 6 of 21 tests kept
- `test_boundary_assets.py`: KEEP 3: the web and Android map encodings describe the same geometry; 1 of 8 tests kept
- `test_coverage_shapes.py`: KEEP 3: the server centroids are the web centroids; 1 of 5 tests kept
- `test_dataset_api.py`: KEEP 1: dataset tokens open only the dataset API and only for live admins; KEEP 1: minting dataset tokens is admin-only, refuses barred accounts, leaks nothing and cannot be forged; KEEP 1: media belongs to its uploader and identity numbers are masked unless a master admin asks; KEEP 2: the stream walks every record and the CSV matches the catalogue; 23 of 48 tests kept
- `test_dataset_token_budget.py`: KEEP 1: wrong passwords close the dataset door and one account is one bucket; 2 of 5 tests kept
- `test_email_outbox.py`: KEEP 1: links are sealed at rest, never logged, never sent expired, and the outbox retries safely; KEEP 1: opt-outs and reserved addresses are honoured; KEEP 2: a mail failure still writes the in-app notice and never raises; 10 of 20 tests kept
- `test_feedback_reports.py`: KEEP 1: feedback reports are created, gated to their reporter and the inbox, and decided once; KEEP 1: a workshop selection cannot compose a predicate the tables lack; 9 of 23 tests kept
- `test_geography.py`: KEEP 2: no state means unplaced rather than a guess; KEEP 2: a subject pin is used and reported as measured; 2 of 23 tests kept
- `test_lgd_register.py`: KEEP 2: every district has one unique code; KEEP 3: the sibling portal carries the same register and service; 3 of 7 tests kept
- `test_lgd_resolve.py`: KEEP 2: a district of another state is never assigned that state, and unknown text is unmatched; 2 of 8 tests kept
- `test_mailer.py`: KEEP 5: refusals are classified for retry and sending without mail is refused; KEEP 1: links stay out of subjects, password messages need their link, notes are escaped; KEEP 1: reserved addresses are recognised; 6 of 12 tests kept
- `test_map_coverage.py`: KEEP 2: planned and held are never added and no payload carries identity or address; KEEP 1: the peer is trusted only when signed and is off without its settings; KEEP 1: only the ministry reads the map, directors see their states, only content admins map places, aliases are audited; 8 of 29 tests kept
- `test_map_crafts.py`: KEEP 2: applying the craft map leaves nothing to move and the seed never undoes an admin decision; 2 of 5 tests kept
- `test_map_narrowing.py`: KEEP 2: a non-state matches nothing and half a pin is not a pin; 2 of 11 tests kept
- `test_map_point_keys.py`: KEEP 2: a capture key is never mistaken for a stated one; 1 of 4 tests kept
- `test_map_point_records_paging.py`: KEEP 5: a map point pages to its last record; 1 of 1 tests kept
- `test_map_points_folding.py`: KEEP 2: unplaced records are reported, never dropped, and folding never changes totals; 3 of 22 tests kept
- `test_notifications_api.py`: KEEP 1: notices are the caller's own and others' are never found or marked; pages are bounded; KEEP 5: unread paging survives opening the last notice; 6 of 11 tests kept
- `test_notifications_db.py`: KEEP 5: notices with mail off are listed and unread paging is stable on a real database; 2 of 2 tests kept
- `test_notify_delivery_db.py`: KEEP 1: hand-on mails the office an expiring link; 1 of 2 tests kept
- `test_notify_delivery_review_db.py`: KEEP 2: approve and hand-on is one transaction and survives a failed delivery; 1 of 3 tests kept
- `test_notify_mailer.py`: KEEP 1: office links are secret and expiring; bad office addresses are refused without a slow match; KEEP 1: each preference governs its own kinds; 4 of 9 tests kept
- `test_place_atlas.py`: KEEP 2: unresolvable places say so and precision is never overstated; 2 of 9 tests kept
- `test_search_embeddings.py`: KEEP 5: search falls back to text when off or failing and one bad document never blocks the rest; 5 of 11 tests kept
- `test_search_index_builders.py`: KEEP 1: no identity value, design workshop data or unshared process reaches the index; KEEP 2: missing records build nothing; 6 of 14 tests kept
- `test_search_merge_links.py`: KEEP 1: only listed sort keys and directions ever reach SQL; 2 of 13 tests kept
- `test_search_triggers.py`: KEEP 1: deleted records and design workshops leave the index at once; KEEP 2: a drain never loses what it read and failed builds are queued again; KEEP 1: a link change reaches the artisan and its dependents; 5 of 13 tests kept
- `test_search_unified.py`: KEEP 1: search is off with its flag and every list applies the permission predicate; KEEP 5: the all view pages every group to its last record; KEEP 3: queries are bounded and unknown sorts are a 422; KEEP 5: an exact title hit ranks first; 8 of 22 tests kept
- `test_shared_map_files.py`: KEEP 3: the shared map files match the other portal; 3 of 6 tests kept

## Script self-tests

### Deleted tests

`scripts/ci/test_failing_first.py`

- `test_a_collection_error_with_the_fix_reverted_is_not_proof`: runner edge case; the three proof verdicts are kept
- `test_a_run_that_writes_no_report_is_not_proof`: runner edge case; the three proof verdicts are kept
- `test_tests_that_only_skip_at_head_fail_the_run`: runner edge case; the three proof verdicts are kept
- `test_a_file_the_fix_added_is_removed_for_the_proof_and_restored`: runner edge case; the three proof verdicts are kept
- `test_identical_revert_paths_are_refused`: runner edge case; the three proof verdicts are kept
- `test_an_unknown_commit_is_refused`: runner edge case; the three proof verdicts are kept
- `test_local_changes_to_a_revert_path_are_left_alone`: runner edge case; the three proof verdicts are kept
- `test_every_entry_is_checked_and_the_tree_is_restored_after_each`: runner edge case; the three proof verdicts are kept
- `test_an_empty_manifest_passes`: manifest parsing; failing_first.py refuses a bad manifest when it runs
- `test_a_well_formed_manifest_loads`: manifest parsing; failing_first.py refuses a bad manifest when it runs
- `test_malformed_manifests_are_refused`: manifest parsing; failing_first.py refuses a bad manifest when it runs
- `test_an_assertion_failure_with_the_fix_reverted_is_proof`: slow real-pytest variant of the kept verdicts
- `test_an_import_error_with_the_fix_reverted_is_not_proof`: slow real-pytest variant of the kept verdicts

`scripts/release_gate/test_gate.py`

- `test_sign_in_then_reads_carry_the_token`: token and result bookkeeping; the read-only and write-refusal tests are kept
- `test_results_record_counts_rows_and_the_verdict`: token and result bookkeeping; the read-only and write-refusal tests are kept
- `test_the_summary_fails_when_nothing_ran_or_a_check_failed`: token and result bookkeeping; the read-only and write-refusal tests are kept

`scripts/tools/test_strip_comments.py`

- `test_docstring_only_bodies_get_pass`: per-format variant; one case per language family is kept
- `test_docstring_followed_by_statement_on_the_same_line`: per-format variant; one case per language family is kept
- `test_files_reading_doc_keep_docstrings`: per-format variant; one case per language family is kept
- `test_crlf_preserved`: per-format variant; one case per language family is kept
- `test_comment_only_file_becomes_empty`: per-format variant; one case per language family is kept
- `test_regex_after_keyword_and_division_after_value`: per-format variant; one case per language family is kept
- `test_regex_with_slash_in_class`: per-format variant; one case per language family is kept
- `test_hashbang_and_js_type_annotations`: per-format variant; one case per language family is kept
- `test_glued_block_comment_keeps_tokens_apart`: per-format variant; one case per language family is kept
- `test_kotlin_crlf`: per-format variant; one case per language family is kept
- `test_java_text_block`: per-format variant; one case per language family is kept
- `test_gradle_kts`: per-format variant; one case per language family is kept
- `test_css`: per-format variant; one case per language family is kept
- `test_sql`: per-format variant; one case per language family is kept
- `test_xml`: per-format variant; one case per language family is kept
- `test_toml`: per-format variant; one case per language family is kept
- `test_properties`: per-format variant; one case per language family is kept
- `test_dotenv`: per-format variant; one case per language family is kept
- `test_a_quoted_heredoc_fed_to_a_shell_is_shell_code`: heredoc variant of the kept shell and workflow cases
- `test_a_workflow_heredoc_fed_to_a_remote_shell_is_stripped`: heredoc variant of the kept shell and workflow cases
- `test_the_workflow_parse_check_reads_shell_heredocs_only`: heredoc variant of the kept shell and workflow cases
- `test_dockerfile`: per-format variant; one case per language family is kept
- `test_plain_yaml_block_scalars_are_data`: per-format variant; one case per language family is kept
- `test_generated_and_minified_content`: scope variant; the exclusions case is kept
- `test_check_write_and_out`: CLI write plumbing; lex errors are kept

## Second pass, 2026-12-24

A second prune of `backend/tests/`, ordered by the CI timings and then by kind, under `docs/trace-programme/TEST_PRUNE_RULES.md`. Edits were deletions only: whole files, whole tests, parametrize cases and loop variants, plus the helpers and seed rows that lost their last reader. No kept assertion was loosened. Where a line in the first-pass sections above names a test or a count that this pass changed, the lists below are current.

The levers:

- Exhaustive role, tier and route fan-outs cut to their boundary cases: the highest tier a rule refuses and the lowest it admits. Lists read from `shared/` stay whole.
- One behaviour tested at two layers keeps the cheaper test that still holds the assertion.
- Byte-identical copies of shared code are tested once, in this portal.
- Banned kinds deleted: source-text reads, copy, mock-only, constants, framework behaviour and internal helpers.

Counted with `count_tests.py`: 459 files and 2751 `def test_` before, 453 and 2295 after. Cases are the collected cases from the integration run before this pass, less the cases removed here.

| | Files | Tests | Cases |
|---|---:|---:|---:|
| Before | 459 | 2751 | 5346 |
| After | 453 | 2295 | 3207 |

Speed changes in the same pass:

- `tests/conftest.py` lowers `security.BCRYPT_ROUNDS` to 4 for the whole session (`_cheap_password_hashes`). `hash_password` reads the constant when it is called, so every password a fixture or a test sets is hashed at cost 4 instead of 12; production keeps 12. Stored hashes made at cost 12, such as the ones `test_password_hash_compat.py` and `test_auth_library_swap.py` verify, still verify at 12, and no test asserts the cost of a new hash.
- The 100,000-row memory test moved from `test_report_xlsx.py` to `test_report_budget.py` as `test_a_production_sized_sheet_of_a_hundred_thousand_rows_stays_within_memory`, behind `REPORT_PRODUCTION=1`. It ran twice per full run before (about 27 s each, in Backend tests and in a DB shard) and now runs once, in the "Report workbook budget" job, whose budget step went from 53 s to 90 s (Checks run 51562601112 against 51523073106). Its assertions are unchanged.

Decided after review:

- `test_record_update_precondition.py` keeps `test_every_update_route_asks_before_it_writes_the_audit_row` and `test_every_update_route_takes_the_key_out_of_the_body`, as the field repository does. They read the route source, but no other test holds that order on the six record update routes, and a route that writes before it asks loses an edit. The interview route's source check went: `test_roster_and_version_live.py` proves that behaviour.
- `test_revision_pii_redaction.py::test_a_client_blob_under_an_identity_key_cannot_smuggle_digits` keeps the list-shaped blob, the only input that is not a dict.
- `test_aadhaar_api.py::test_with_both_flags_off_every_route_is_a_404_even_unauthenticated` keeps all twelve routes. Each route declares its own flag dependency, so each entry is the only check on that route while Aadhaar ships dark.
- `test_media_naming.py` stays in both portals. `naming.file_name` puts the portal's own `naming_portal.PORTAL` first in every name, and that module is not pinned, so the length fit in `test_a_long_name_keeps_its_tail_and_its_number` differs between the portals.
- The field repository deletes its copies of `test_data_explorer_memory.py`, `test_data_explorer_round5.py`, `test_data_transcripts_paging.py` and `test_data_transcripts_docx.py`. The copies here run the same code, pinned in `shared/transcription.sha256`, with the portal-specific collaborators patched.
- It deletes its copy of `test_data_explorer_reach.py` too. The copy here runs only pinned code, and the field repository's own path through its `data_browser` is proved there by `test_data_explorer_reach_db.py::test_every_by_workshop_folder_counts_what_its_zip_walk_holds`.

Checks no test makes any more:

- Two route checks were deleted as source-text: one that every verb counts a refused run against the daily cap, and the `ai_layers.check_placement` refusal of an impossible rung.
- Four ministry rules lost their only test: the sanction-order delete authority and its 409, admins left out of the designer directory, the weekly-digest kill switch, and a negative sanction amount.
- The tree sort test orders name ascending, recorded descending and duration ascending. No test orders by size, type, added or modified, or by name descending.
- A14 in `docs/DATA_EXPLORER.md`: statement counts that stay flat as a folder grows, and the manifest memory bound. These were performance checks.

Nothing was kept whole only because a workflow names it, and no CI job or step is left empty. `failing_first.json`, `targeted.txt`, `targeted-0.0.4-fix.txt` and the `pyproject.toml` per-file ignores name nothing that was deleted. `ruff format --check` already failed on 375 test files at the base commit, and no edited file is formatted worse than it was.

By area, with every deleted file and test and its reason:

| Area | Files before | Files after | Tests before | Tests after | Cases before | Cases after |
|---|---:|---:|---:|---:|---:|---:|
| Sign-in, passwords, two-step, providers and Aadhaar | 34 | 34 | 293 | 255 | 455 | 337 |
| Permissions, access gate, rosters and privacy | 25 | 25 | 177 | 152 | 644 | 306 |
| Design workshop access, approvals, grants and oversight | 28 | 28 | 207 | 159 | 308 | 181 |
| Designers, workshops and outcomes | 28 | 28 | 137 | 112 | 159 | 115 |
| Stages, custom sections, ratings, reviews and tasks | 20 | 18 | 154 | 119 | 1092 | 132 |
| Annual plan, sanction orders, ministry exports, badges, digests, notifications and usage | 42 | 42 | 229 | 189 | 302 | 209 |
| Record writes, provenance, references and rich text | 24 | 24 | 168 | 140 | 264 | 226 |
| Platform: idempotency, rate limits, proxies, request contract, releases and tool links | 29 | 28 | 132 | 109 | 218 | 179 |
| AI features, dictation, transcript insights and media access | 45 | 44 | 265 | 230 | 392 | 265 |
| Data explorer, data report routes, datasets, search and exports | 36 | 36 | 187 | 126 | 206 | 135 |
| Artisans, crafts, maps, geography and cross-portal | 41 | 39 | 195 | 167 | 405 | 340 |
| Questionnaire | 15 | 15 | 92 | 69 | 113 | 88 |
| Shared trees: transcription, data explorer units, field voices, questionnaire, archive | 31 | 31 | 255 | 208 | 470 | 376 |
| Left to other lanes and the lane coordinator, or off limits this pass | 61 | 61 | 260 | 260 | 318 | 318 |
| **Total, backend/tests** | **459** | **453** | **2751** | **2295** | **5346** | **3207** |

### Sign-in, passwords, two-step, providers and Aadhaar

Deleted tests:

`test_aadhaar_fingerprint.py`

- `test_seal_replaces_the_number_with_its_fingerprint_and_last_four`: same behaviour at two layers: test_the_register_stores_a_fingerprint_finds_duplicates_and_leaks_nothing reads the stored row back (fingerprint, last four, no number)
- `test_the_lookup_matches_the_fingerprint_only`: internal helper exercised through a public path: the register test looks numbers up by POST and GET and misses a fresh one
- `test_an_encoded_artisan_carries_the_mask_and_never_the_fingerprint`: same behaviour at two layers: the register test reads the artisan as designer and admin and asserts the mask and no fingerprint; the legacy-column branch is dead (column dropped)
- `test_the_edit_history_records_one_valueless_aadhaar_change`: same behaviour at two layers: the register test edits the number and asserts the revisions endpoint carries neither number nor fingerprint
- `test_the_drop_migration_ships_guarded`: source-text read of an applied migration file plus a constant; the migration is immutable once applied

`test_aadhaar_offline.py`

- `test_qr_signed_by_an_untrusted_key_is_refused`: same refusal at two layers: test_aadhaar_api.py::test_tampered_qr_is_refused_and_changes_nothing posts a QR signed by an untrusted key and asserts signature_invalid

`test_aadhaar_online.py`

- `test_correct_otp_authenticates`: same happy path at two layers: test_aadhaar_api.py::test_online_otp_verifies_an_account_and_throttles verifies an OTP through the route with the same FakeAsa

`test_account_provisioning.py`

- `test_an_address_is_one_account_in_any_letter_case`: same 409 as test_one_step_account_creation.py::test_a_duplicate_names_the_existing_account (upper-cased address, exact detail and existing id)

`test_account_security_review.py`

- `test_one_identifier_typed_two_ways_is_one_key`: internal helper exercised through the route: test_an_unknown_address_answers_exactly_as_a_real_one_does sends the respelled address and gets 429, and a different address starts fresh

`test_auth_identity_and_password_links.py`

- `test_a_token_longer_than_the_cap_is_refused_before_any_hmac`: same refusal over HTTP in test_both_doors_give_one_answer_over_http[over-long], which also proves both doors answer it alike
- `test_the_fingerprint_changes_when_the_password_changes`: internal helper exercised through the public path: test_password_change_enforcement.py::test_a_token_ends_when_the_password_it_was_opened_with_does
- `test_the_account_budget_closes_after_enough_failures`: same budget at the route: test_change_password_budget.py::test_a_stolen_session_cannot_guess_the_current_password_forever and test_account_security_review.py::test_an_unknown_address_answers_exactly_as_a_real_one_does ([401]*10 + [429])
- `test_one_account_is_one_bucket_however_it_was_addressed`: separate buckets per identifier are shown at the route by test_account_security_review.py::test_an_unknown_address_answers_exactly_as_a_real_one_does (the second address starts fresh at 401)
- `test_nobody_may_reset_their_own_credentials_through_a_provisioning_door`: same refusal at the routes: test_account_provisioning.py::test_nobody_sets_their_own_password_or_flag_here and ::test_nobody_mints_themselves_a_link
- `test_the_access_approval_never_writes_an_existing_account`: mock-built copy of test_account_provisioning.py::test_an_approval_never_changes_an_existing_account_or_its_links (role kept, link still valid)
- `test_every_password_field_shares_one_ceiling`: framework behaviour and a constant: Pydantic max_length on four schemas plus MAX_PASSWORD_LENGTH == 200; the byte cap that bounds bcrypt work is test_password_hash_compat.py
- `test_two_password_accounts_on_one_mailbox_refuse_the_google_sign_in`: mock-built copy of test_account_provisioning.py::test_two_password_accounts_on_one_mailbox_are_refused_rather_than_guessed (409, no account made)
- `test_the_access_line_for_a_link_check_never_carries_the_token`: same redacted line asserted through the installed logger by test_importing_the_application_puts_the_filter_on_uvicorns_access_logger
- `test_the_filter_never_raises_over_a_line_it_cannot_read`: mock-driven failure of an internal helper that pins fail-open logging; not a security, data or contract guard
- `test_the_rate_limiter_treats_both_doors_alike`: constants: asserts two paths are absent from private prefix tuples

`test_auth_limitations.py`

- `test_a_stale_google_token_is_refused`: same refusal (stale Google proof, x-confirm-provider, no hash written) in test_forgot_password_and_account_help.py::test_without_a_fresh_provider_sign_in_it_is_asked_to_confirm, which also sends no proof at all
- `test_a_fresh_google_token_sets_the_password_and_tells_the_owner`: covered: fresh Google proof sets the first password in test_forgot_password_and_account_help.py::test_a_provider_only_account_sets_a_first_password_with_a_fresh_provider_sign_in; the PASSWORD_ADDED mail in test_account_security_review.py::test_a_first_password_on_a_two_step_account_needs_the_code
- `test_a_two_step_account_needs_the_code_after_the_proof`: same flow (missing code, wrong code, no hash, right code) in test_account_security_review.py::test_a_first_password_on_a_two_step_account_needs_the_code, the copy both portals hold
- `test_a_proof_issued_beyond_the_future_leeway_is_not_fresh`: internal helper (_issued_recently) exercised through the route by test_a_google_token_issued_in_the_future_is_refused

`test_identity_masking.py`

- `test_the_registry_and_the_api_mask_the_card_number_identically`: formatter consistency; the full number never printed is test_no_surface_built_from_the_registry_prints_a_full_number, the Aadhaar mask on exports is test_aadhaar_fingerprint.py::test_every_export_surface_prints_the_mask_from_the_last_four
- `test_both_masked_numbers_are_dropped_and_real_ones_are_kept`: internal helper exercised through a public path: test_saving_the_form_with_both_numbers_masked_writes_neither and test_a_real_new_card_number_still_saves drive the same function through PATCH; a real Aadhaar saving is the fingerprint register/edit test

`test_join_card_issuer_removed.py`

- `test_a_removed_designer_cannot_readmit_themselves_with_their_own_card`: variant of test_a_card_stops_admitting_anyone_once_its_issuer_is_removed: redeem() refuses on _issuer_still_admits before it looks at who redeems, so the issuer and a colleague take the same path

`test_oidc_sign_in.py`

- `test_a_token_signed_by_an_unpublished_key_is_refused`: same branch as test_a_tampered_payload_is_refused (the stranger key carries kid rsa-1, so both fail the signature under the published key); the route-level forged token is test_oidc_sign_in_admission.py::test_a_forged_token_is_refused_with_one_sentence_and_no_detail

`test_password_change_enforcement.py`

- `test_a_flagged_account_is_refused_with_the_status_the_header_and_the_sentence`: same refusal (401, header, sentence) at real routes in test_everything_else_is_a_401_that_says_why, which also proves the routes call the guard
- `test_every_bearer_token_the_application_mints_is_bound_to_a_password`: source-text read (ast over app/*.py); both mint sites are proved bound by test_a_session_opened_with_a_temporary_password_ends_when_it_is_replaced, test_a_sign_in_that_raced_a_reset_is_refused_on_first_use and test_a_dataset_token_is_retired_for_good_by_a_new_password_or_a_raised_flag
- `test_changing_the_password_releases_the_account_and_hands_back_a_session`: covered: release, fresh token and cleared flag by test_a_session_opened_with_a_temporary_password_ends_when_it_is_replaced; the unbound old token ending by test_account_security_review.py::test_a_password_change_ends_tokens_that_carry_no_fingerprint
- `test_a_voluntary_change_ends_the_other_sessions_too`: covered: other sessions ending by test_a_session_opened_with_a_temporary_password_ends_when_it_is_replaced (same credential binding), an unflagged change by test_a_browser_may_send_the_change_and_read_the_token_it_hands_back, sign-in with the new password by test_a_dataset_token_is_retired_for_good_by_a_new_password_or_a_raised_flag

`test_secret_verdicts.py`

- `test_a_verdict_written_under_a_different_pepper_is_ignored_not_trusted`: follows from two kept tests: test_the_fingerprint_is_peppered_so_a_guessed_key_cannot_be_confirmed_from_a_dump (a new pepper changes the fingerprint) and test_rotating_the_environment_key_invalidates_its_verdict (a fingerprint mismatch voids the verdict through the same _still_describes_current_key)

`test_signin_role_contract.py`

- `test_the_vectors_at_sign_in_never_move_an_existing_account`: asserts the vector file against itself and calls no code; test_signin_role_once.py::test_an_existing_account_signs_in_at_its_own_role drives sign-in over the same existingAccountAtSignIn vectors

`test_signin_role_once.py`

- `test_no_sign_in_door_writes_a_role_from_the_list`: source-text read (inspect.getsource); test_an_existing_account_signs_in_at_its_own_role asserts no role reaches any update

`test_two_factor.py`

- `test_disable_with_an_authenticator_code`: one disable proof per portal: test_setup_enable_status_new_codes_and_disable disables through the route and signs in without a challenge; an authenticator code reaching disable is test_disable_and_recovery_codes_spend_the_same_budget[disable]

`test_user_identity_cache.py`

- `test_every_module_that_writes_a_user_row_also_invalidates_the_identity_cache`: source-text read: regex over every backend .py file plus a hard-coded writer list; behaviour stays guarded by test_a_demotion_lands_on_the_next_request_once_the_write_invalidates and the TTL backstop test
- `test_a_missing_user_is_never_cached_so_it_401s_every_single_time`: query-count and internal cache state; a deleted account refused is test_a_deleted_account_stops_authenticating_immediately

Cases cut:

- `test_aadhaar_fingerprint.py::test_an_aadhaar_in_a_logged_query_string_is_redacted`, 4 to 2: exhaustive variants: "+" and "-" are the same character class as space; kept no separator and the %20 branch
- `test_aadhaar_fingerprint.py::test_every_spelling_of_one_number_is_one_fingerprint`, 4 to 3: exhaustive variants: one spelling per separator class kept (whitespace, ASCII hyphen, Unicode dash); surrounding spaces are the whitespace class
- `test_aadhaar_fingerprint.py::test_no_key_means_nothing_is_stored_or_matched`, 1 to 1: exhaustive variants: loop of 3 keys cut to missing (None) and too short; "" is the same length check
- `test_aadhaar_fingerprint.py::test_only_the_normalised_number_is_ever_fingerprinted`, 6 to 3: exhaustive variants: one input per refusal branch kept (unnormalised spaced, full-width digits, non-string None)
- `test_aadhaar_kms_signing.py::test_the_boot_check_refuses_the_wrong_kind_of_key`, 4 to 3: exhaustive variants: one case per refused condition (spec RSA_4096, usage, state); ECC is the same spec check
- `test_aadhaar_log_retention.py::test_the_archive_period_cannot_be_set_below_five_years`, 2 to 1: exhaustive variants: 4 years is the edge below five; 0 is the same refusal
- `test_aadhaar_names.py::test_names_that_are_different_people_do_not`, 6 to 3: exhaustive variants: the nearest refusals kept (similar first name, single shared token, empty name)
- `test_aadhaar_names.py::test_names_that_are_the_same_person_match`, 12 to 3: exhaustive variants: one case per loosest accepting rule kept (initials, spelling variants, one name contains the other)
- `test_aadhaar_offline.py::test_anything_that_is_not_a_secure_qr_is_refused_as_such`, 5 to 3: exhaustive variants: one input per refusal branch kept (non-digit "hello", zlib "12345", zero "0")
- `test_aadhaar_online.py::test_invalid_numbers_never_leave_the_server`, 1 to 1: exhaustive variants: loop of 4 bad numbers cut to 12 digits failing the UID rule and 13 digits
- `test_account_provisioning.py::test_each_provisioning_tier_creates_an_account_that_signs_in_at_once`, 3 to 1: exhaustive variants: 3 provisioning tiers cut to MINISTRY_ADMIN, the lowest that provisions; admin and master create accounts in kept tests
- `test_account_provisioning.py::test_no_account_is_created_on_a_mailbox_another_account_uses`, 1 to 1: loop variants: 3 actor/spelling pairs cut to 2 (dot-less; dotted, +tag, googlemail); the third was the same Gmail fold
- `test_account_provisioning.py::test_no_account_is_moved_onto_another_accounts_mailbox_and_its_owner_keeps_everything`, 1 to 1: loop variants: ministry and admin cut to admin, who skips the bar checks so only the mailbox check stops the move
- `test_account_provisioning.py::test_nobody_sets_their_own_password_or_flag_here`, 3 to 2: exhaustive variants: 3 provisioning tiers cut to the lowest (MINISTRY_ADMIN) and the highest (MASTER_ADMIN)
- `test_account_provisioning.py::test_revoking_a_link_needs_the_same_authority_as_issuing_it`, 1 to 1: loop variants: admin and ministry refused cut to admin, the highest tier refused for a peer's link
- `test_account_provisioning.py::test_the_tiers_that_promote_but_do_not_provision_are_refused`, 3 to 1: exhaustive variants: 3 refused tiers cut to REGIONAL_DIRECTOR, the highest that may not provision
- `test_auth_identity_and_password_links.py::test_a_link_is_redeemable_while_its_issuer_could_still_manage_the_account`, 8 to 3: exhaustive variants: kept no issuer, master issuer on a master, and the equal-rank edge (MINISTRY_ADMIN on MINISTRY_ADMIN); a non-master issuer still allowed is test_account_provisioning.py::test_a_link_cannot_be_redeemed_with_the_temporary_password (ministry link redeemed through set-password, which calls issuer_still_manages), promotion past the issuer is ::test_a_promotion_withdraws_the_links_a_lower_provisioner_issued
- `test_auth_identity_and_password_links.py::test_a_password_link_is_authorised_on_the_target`, 11 to 3: exhaustive variants: kept MINISTRY_ADMIN on its own tier refused, on REGIONAL_DIRECTOR allowed, REGIONAL_DIRECTOR (highest non-provisioner) refused; admin/master peers are route-tested in test_account_provisioning.py and test_account_security_review.py
- `test_auth_identity_and_password_links.py::test_only_a_credentials_value_leaves_the_access_line`, 7 to 3: exhaustive variants: kept every credential name (mixed case), a percent-encoded name, and look-alike names left alone; Token=, empty value, no credential and empty query dropped
- `test_auth_identity_and_password_links.py::test_only_an_admin_carries_an_ended_empanelment_onto_an_active_one`, 4 to 2: exhaustive variants: kept MINISTRY_ADMIN refused (highest non-admin) and ADMIN allowed (lowest admin), the is_admin edge in assert_not_escaping_a_bar
- `test_auth_identity_and_password_links.py::test_the_master_admins_mailbox_is_every_spelling_of_it_and_its_account_only_one`, 1 to 1: loop variants: 4 spellings cut to the dotless +tag googlemail one; route spellings are in test_account_provisioning.py::test_nobody_but_a_master_admin_puts_an_account_on_any_spelling_of_its_mailbox
- `test_auth_identity_and_password_links.py::test_the_masters_google_sign_in_promotes_no_account_somebody_else_holds_a_password_to`, 4 to 3: exhaustive variants: DESIGNER dropped; ADMIN (highest non-master holding a password) refused, the master's own and a password-less account promoted
- `test_auth_identity_and_password_links.py::test_the_provisioning_script_never_repeats_what_was_typed`, 4 to 3: --password case is test_account_provisioning.py::test_the_password_comes_from_the_environment_and_is_never_echoed (argvPassword); the three argparse echo paths stay
- `test_identity_masking.py::test_no_surface_built_from_the_registry_prints_a_full_number`, 2 to 1: vacuous case: the artisan row holds no full Aadhaar number (only fingerprint and last four), so the AADHAAR case cannot fail; PEHCHAN kept
- `test_identity_photo_retention.py::test_anything_that_is_not_the_word_store_resolves_to_discard`, 3 to 1: exhaustive variants: kept the truthy non-string (True); None is test_over_http_a_body_with_no_decision_at_all_still_deletes, an unknown word is test_the_stamp_cannot_be_talked_into_saying_store, "discard" is the plain value
- `test_identity_photo_retention.py::test_only_the_designer_set_may_decide`, 3 to 2: exhaustive variants: kept RESEARCHER (just below DESIGNER) and PROFESSOR (ranked above DESIGNER yet outside the set); FIELD_CONTRIBUTOR is the same refusal
- `test_jwt_compat.py::test_a_token_jose_minted_decodes_to_the_same_claims`, 3 to 1: exhaustive variants: session, dataset and legacy tokens take the one decode path; session kept
- `test_jwt_compat.py::test_what_jose_refused_is_refused`, 3 to 2: exhaustive variants: kept alg none and a malformed token; the empty string is the same malformed branch
- `test_oidc_sign_in.py::test_a_yahoo_address_needs_email_verified`, 4 to 2: exhaustive variants: _truthy accepts only True or "true"/"1"; kept a missing claim (None) and the string "false"
- `test_oidc_sign_in.py::test_an_algorithm_outside_rs256_and_es256_is_refused_before_any_key_is_read`, 3 to 2: exhaustive variants: one allow-list check; kept alg none and HS256 (algorithm confusion); RS512 is the same refusal
- `test_one_step_account_creation.py::test_strictly_below_and_only_master_makes_an_admin`, 7 to 3: exhaustive variants: kept admin->ADMIN refused and master->ADMIN allowed (only master makes an admin) and admin->MINISTRY_ADMIN allowed; the 3 ministry cases are test_account_provisioning.py::test_a_ministry_admin_creates_only_below_its_own_tier, and a non-provisioner refused is test_account_provisioning.py::test_the_tiers_that_promote_but_do_not_provision_are_refused[regional]
- `test_password_change_enforcement.py::test_a_credential_claim_this_code_could_not_have_written_is_refused`, 5 to 3: exhaustive variants: one case per branch of deps.py (not a string: None; not ASCII; well-formed but wrong); 42 and "" repeated the first and last
- `test_password_change_enforcement.py::test_every_allow_listed_route_lets_a_flagged_account_through`, 1 to 1: loop variants: 7 allow-listed routes cut to the 5 with no other cover (/api/auth/me, logout, consent GET and POST, release check); /api/me and change-password are reached by a flagged account at the route in test_change_password_budget.py::test_the_temporary_password_cannot_be_chosen_again
- `test_password_change_enforcement.py::test_everything_else_is_a_401_that_says_why`, 6 to 2: exhaustive variants: 6 routes cut to one read (GET /api/users/directory) and one write (POST /api/questionnaires); every route goes through the one get_current_user check
- `test_password_hash_compat.py::test_a_hash_passlib_wrote_answers_as_it_did`, 16 to 8: exhaustive variants: one case per edge of verify_password (wrong text, UTF-8, the 72-byte cut both ways, a cut inside a character, NUL, exactly 4096 bytes and 4097); repeats of the same edge dropped
- `test_password_hash_compat.py::test_what_passlib_refused_to_hash_is_still_refused`, 3 to 2: exhaustive variants: the ASCII over-length case is the weaker copy of the 2049 x 2-byte one (over the byte cap while under it in characters); NUL stays
- `test_provider_secret_hygiene.py::test_no_provider_call_carries_its_key_in_the_url`, 5 to 2: exhaustive variants: kept gemini (the one provider whose API takes ?key=, the leak this guards) and whisper as a header-auth provider; elevenlabs, deepgram and openai-chat send the key the same way
- `test_provider_secret_hygiene.py::test_redact_secrets_blanks_a_credential_in_a_query_string`, 4 to 2: exhaustive variants: kept access_token and the case-insensitive X-Amz-Signature; key= is redacted through the public path in test_a_job_failure_is_redacted_before_it_reaches_the_error_column
- `test_runtime_database_url.py::test_a_local_dsn_is_returned_character_for_character`, 1 to 1: exhaustive variants: loop of 6 DSNs cut to one per local-host rule (loopback 127.0.0.1, named host db, private 10.x)
- `test_signin_role_once.py::test_an_existing_account_signs_in_at_its_own_role`, 8 to 4: exhaustive variants: the shared vectors stay whole; the local rostered axis cut to designer-roster, the only branch that could raise a role (an existing account returns before the roster is read)
- `test_two_factor.py::test_a_microsoft_or_yahoo_sign_in_is_challenged`, 2 to 1: exhaustive variants: Microsoft and Yahoo both pass through login_with_oidc to the one challenge point in login(); Microsoft kept
- `test_two_factor.py::test_rfc_6238_appendix_b_sha1_vectors`, 6 to 3: exhaustive variants: kept the smallest, a mid and the 64-bit-counter RFC vectors (the set FR already runs)

Helpers removed with their last user:

- `test_aadhaar_fingerprint.py`: `BACKEND,DROP_MIGRATION`: constants lost their last user with test_the_drop_migration_ships_guarded
- `test_account_provisioning.py`: `_run_the_script_scenarios`: 9 of 15 script runs had no reader (dry, made, final and 6 google-only runs); its unused stamp argument went with them
- `test_account_provisioning.py`: `_the_mailbox_parity`: world["parity"] had no reader (its test went in the first pass); the seed now returns people only
- `test_account_provisioning.py`: `world`: dead seed rows no kept test reads: assistant, googleOnly, adminBarred, 3 ended empanelments, 7 of 8 BARRED_ACCOUNTS, PLANTS, ACTIVE_EMPANELMENTS, barredGmail, legacyCase, leg.acy pending row
- `test_account_security_review.py`: `world`: dead seed rows no kept test reads: googler, temp, linked, selfBudget, adminBudget
- `test_auth_limitations.py`: `mail_on`: fixture lost its last user; mailer import with it
- `test_auth_limitations.py`: `world`: dead seed rows no kept test reads: fresh, stale, microsoft, twoStep, rekey, backfillA, backfillB, yahoo, ordering, microsoftTwoStep
- `test_change_password_budget.py`: `world`: dead seed rows no kept test reads: sharer, googler
- `test_jwt_compat.py`: `JOSE_TOKENS,JOSE_CLAIMS[dataset,legacy-no-cred]`: vector entries lost their last user
- `test_one_step_account_creation.py`: `world`: dead seed row: the ministry actor lost its last reader with the cut cases
- `test_password_change_enforcement.py`: `world`: dead seed rows: changer, adminFlagged, master, googler, voluntary, googlePassword; NEW_PASSWORD, ast and Path lost their last user
- `test_suspension_revokes_sessions.py`: `world`: dead seed rows no kept test reads: demoted, relabelled, twicebarred, empanelledbypatch, workshopprofessor (ADMITTED_AS left empty, its only entry was that seed)
- `test_two_factor.py`: `ON,OFF[yahoo,disable,pending,plain,stale,no-leak,fully-locked,mail,lapsed,window,concurrent-http,escalate,decay-25,decay-23]`: seeded accounts that no remaining test uses (14 users and 14 roster rows fewer in the module fixture)
- `test_user_identity_cache.py`: `BACKEND_ROOT,_CountingUsers.query_count,_Identity.get_many`: helpers lost their last user (get_many had none already)

Kept although slow:

- `test_account_provisioning.py::test_a_password_set_for_somebody_else_is_temporary_and_ends_their_sessions`: 2.8 s: sleep(1.1) is the one-second session cut-off; the only DR test that an admin-set password is temporary and ends sessions
- `test_account_provisioning.py::world`: module setup billed to the first test (8.7 s): seeds and 6 script runs every kept test reads; dead seeds and runs removed above
- `test_account_security_review.py::test_an_unknown_address_answers_exactly_as_a_real_one_does`: 3.3 s each: 11 known + 11 unknown attempts against the fixed-cost decoy hash are the assertion; login and dataset-token are separate lookups, each must not enumerate
- `test_change_password_budget.py::test_the_temporary_password_cannot_be_chosen_again`: 7.8 s: _ACCOUNT_FAILURES + 2 re-typed passwords, each a bcrypt check, are the assertion that a refused re-type is not charged as a guess; the only test of that rule
- `test_password_change_enforcement.py::test_a_dataset_token_is_retired_for_good_by_a_new_password_or_a_raised_flag`: 4.3 s: three password changes and a sleep(1.1) for the one-second cut-off; the only test that dataset tokens end on a new password or a raised flag
- `test_two_factor.py::test_setup_enable_status_new_codes_and_disable`: 3.68 s (bcrypt of 20 recovery codes): the one enrol, regenerate and disable journey; bcrypt cost is lowered separately

### Permissions, access gate, rosters and privacy

Deleted tests:

`test_admin_serve_as.py`

- `test_is_admin_is_still_exactly_the_two_platform_tiers`: trivial constants: is_admin is a set literal; a widening fails test_permission_matrix.py::test_no_rank_below_admin_hands_a_recording_to_the_transcription_provider[MINISTRY_ADMIN]
- `test_nobody_grants_themselves_designer_access`: same refusal at the route in test_nobody_appoints_themselves_to_any_of_the_four_posts (viewers PUT)
- `test_the_questionnaire_form_patch_refuses_a_holder_everything_and_writes_nothing`: mocked handler; same refusals with read-back at the route in test_a_post_holder_files_no_record_into_the_workshop_and_takes_none_out[questionnaire] and test_a_post_holder_edits_and_deletes_no_record_filed_under_their_workshop[questionnaire]
- `test_a_content_admin_holding_a_post_is_still_refused_the_workshop`: tier variant of test_a_post_holder_cannot_write_the_workshop_even_through_the_admin_route (content-admin post holder refused the stage write and the delete)

`test_directorate_tiers.py`

- `test_no_directorate_tier_needs_a_designer_roster_row_and_none_can_suspend_it`: trivial constants: asserted ROLE_RANK numbers

`test_dw_inspector_scope.py`

- `test_an_inspector_with_no_scope_row_cannot_open_a_workshop`: same 404 as test_an_inspector_assigned_elsewhere_is_refused_this_workshop and test_an_admin_with_no_inspection_sees_an_empty_list_and_not_everything
- `test_an_inspector_cannot_save_a_stage`: same rule before the database in test_dw_inspector_scope_gate.py::test_an_inspector_is_refused_every_write_door_before_the_database (stage PUT)
- `test_the_inspection_surface_refuses_a_role_that_can_hold_no_inspection`: same rule before the database in test_dw_inspector_scope_gate.py::test_every_tier_that_cannot_hold_an_inspection_is_refused_the_surface
- `test_only_an_admin_assigns_an_inspection`: same rule before the database (nothing written) in test_dw_inspector_scope_gate.py::test_only_an_assigner_reads_or_writes_the_inspection_roster
- `test_a_co_designer_on_the_workshop_cannot_inspect_it`: same separation refusal (viewer row = designer access) in test_admin_serve_as.py::test_an_author_never_inspects_or_supervises_the_workshop
- `test_a_designer_cannot_be_assigned_an_inspection`: same tier refusal in test_admin_serve_as.py::test_a_role_that_may_not_inspect_is_still_a_422[DESIGNER]; the route wiring stays in test_a_barred_inspector_is_refused
- `test_no_route_anywhere_updates_or_deletes_a_correction_suggestion`: route-table shape

`test_dw_inspector_scope_gate.py`

- `test_an_inspector_still_writes_no_workshop_content`: trivial constants: asserted the literal value of WRITABLE_TABLES
- `test_an_inspection_row_does_not_satisfy_has_viewer_grant`: internal helper exercised through the route by test_dw_inspector_scope.py::test_an_inspection_row_is_invisible_on_the_designer_surface
- `test_a_viewer_row_does_not_satisfy_has_inspection_scope`: internal helper exercised through the route by test_dw_inspector_scope.py::test_a_viewer_row_is_invisible_on_the_inspection_surface

`test_inspector_tier.py`

- `test_an_inspector_may_not_review_a_peer_or_anyone_above`: same rank comparison as test_directorate_tiers.py::test_no_directorate_tier_reviews_a_peer_or_anybody_above_it
- `test_an_inspector_has_no_design_workshop_authority`: constants; the refusal at the route is test_dw_inspector_scope_gate.py::test_an_inspector_is_refused_every_write_door_before_the_database
- `test_an_inspector_is_not_an_admin`: trivial constants: is_admin is a set literal; has_rank is a comparison

`test_permission_matrix.py`

- `test_editing_is_narrower_than_reviewing_below_professor`: same two predicates at the stronger edge (INSPECTOR, highest tier below the PROFESSOR edit floor) in test_inspector_tier.py::test_an_inspector_may_not_rewrite_what_it_may_review
- `test_this_matrix_still_covers_every_tier_that_exists`: trivial constants: asserted the file's own tier tuples equal deps sets; with every list cut to boundary cases there is nothing left to keep in step

`test_revision_pii_redaction.py`

- `test_clearing_a_phone_number_does_not_copy_it_into_the_ledger`: subset of test_no_redacted_column_leaks_its_value_on_retraction, which clears phone among every redacted field

`test_roster_rewrite_atomic.py`

- `test_a_failed_insert_does_not_commit_the_wipe_that_preceded_it`: subsumed by test_a_failed_roster_write_also_rolls_back_the_row_and_its_audit_row (artisan rewrite then craft failure, both rosters, the row and the ledger checked)
- `test_the_craft_roster_has_the_same_protection`: subsumed by test_a_failed_roster_write_also_rolls_back_the_row_and_its_audit_row (same failure point, more checked)

`test_viewer_grant_role_gate.py`

- `test_an_inspector_holding_a_viewer_row_still_cannot_come_through_this_door`: same role check (read and edit share it) as test_a_grant_is_not_honoured_once_the_account_leaves_the_workshop_roles[INSPECTOR]
- `test_an_admin_holding_a_post_on_the_workshop_cannot_write_it`: same rule at the route in test_admin_serve_as.py::test_a_post_holder_cannot_write_the_workshop_even_through_the_admin_route (write refused, read kept)

Cases cut:

- `test_admin_serve_as.py::test_a_post_holder_files_no_record_into_the_workshop_and_takes_none_out`, 6 to 6: loop variants: assert_payload_workshop has two branches (record filed under the held workshop, destination is the held workshop); unfile and move in kept, move out and file-a-loose-record-in dropped; all 6 kinds kept (each route wires the guard itself)
- `test_admin_serve_as.py::test_a_post_holder_rewrites_nothing_of_their_workshop_from_the_review_queue`, 6 to 2: exhaustive variants: one route with two branches (media vs every filed record); artisan and media kept
- `test_admin_serve_as.py::test_a_role_that_may_not_inspect_is_still_a_422`, 4 to 2: exhaustive variants: REGIONAL_DIRECTOR (highest tier outside INSPECTION_HOLDER_ROLES) and DESIGNER kept
- `test_app_url_guard.py::test_production_refuses_to_boot_on_a_local_or_plain_http_app_url`, 8 to 4: exhaustive variants: one URL per branch of app_url_problem (empty, not https, local host name, private address)
- `test_directorate_tiers.py::test_a_token_containing_the_word_admin_still_passes_no_admin_gate`, 3 to 1: exhaustive variants: MINISTRY_ADMIN is the one token containing ADMIN
- `test_directorate_tiers.py::test_deleting_a_record_and_acting_on_somebody_elses_stay_content_admin_or_owner`, 3 to 2: exhaustive variants: REGIONAL_DIRECTOR (highest refused) and MINISTRY_ADMIN (lowest allowed) kept
- `test_directorate_tiers.py::test_each_tier_mints_at_or_below_itself_and_is_refused_everything_above`, 3 to 1: exhaustive variants: one rank comparison; MINISTRY_ADMIN (refused ADMIN and MASTER_ADMIN, both sentences) kept
- `test_directorate_tiers.py::test_each_tier_reviews_exactly_the_tiers_ranked_strictly_below_it`, 3 to 1: exhaustive variants: one rank comparison; ASSISTANT_DIRECTOR (first tier above the PROFESSOR floor) kept
- `test_directorate_tiers.py::test_no_directorate_tier_reviews_a_peer_or_anybody_above_it`, 3 to 1: exhaustive variants: MINISTRY_ADMIN (the tier just below ADMIN) kept
- `test_directorate_tiers.py::test_no_rank_buys_design_workshop_authority_because_every_one_of_those_gates_is_a_set`, 3 to 2: exhaustive variants: ASSISTANT_DIRECTOR and MINISTRY_ADMIN cover both branches (REGIONAL_DIRECTOR mirrors ASSISTANT_DIRECTOR)
- `test_directorate_tiers.py::test_provisioning_did_not_make_any_directorate_tier_an_admin`, 3 to 2: exhaustive variants: REGIONAL_DIRECTOR (refused) and MINISTRY_ADMIN (may provision) kept
- `test_directorate_tiers.py::test_the_three_tiers_read_design_workshop_data_on_screen_and_cannot_export_it`, 3 to 1: exhaustive variants: MINISTRY_ADMIN (highest tier refused export) kept
- `test_dw_inspector_scope.py::test_a_suggestion_on_a_report_nobody_handed_in_is_refused_and_writes_no_row`, 4 to 1: exhaustive variants: every status outside UNDER_REVIEW takes one branch; COMPLETE (the status before handing in) kept
- `test_dw_inspector_scope_gate.py::test_every_tier_that_cannot_hold_an_inspection_is_refused_the_surface`, 14 to 2: exhaustive variants: computed set of 7 tiers cut to REGIONAL_DIRECTOR, the highest tier outside INSPECTION_HOLDER_ROLES; both paths kept
- `test_dw_inspector_scope_gate.py::test_only_an_assigner_reads_or_writes_the_inspection_roster`, 12 to 4: exhaustive variants: 6 tiers cut to REGIONAL_DIRECTOR (highest below OVERSIGHT_ASSIGNER_ROLES) and INSPECTOR (holds inspections, assigns none)
- `test_inspector_tier.py::test_an_inspector_holds_nothing_gated_at_professor_or_admin`, 6 to 2: exhaustive variants: two PROFESSOR-floor predicates kept (INSPECTOR is the highest tier below that floor); crafts and workshops are refused at the route in test_permission_matrix.py, admin-only predicates are far from the edge
- `test_inspector_tier.py::test_an_inspector_may_not_rewrite_what_it_may_review`, 1 to 1: loop variants: DESIGNER (highest tier below INSPECTOR) kept
- `test_permission_matrix.py::test_a_researcher_or_designer_cannot_create_or_update_a_craft_or_workshop`, 6 to 4: exhaustive variants: RESEARCHER dropped; INSPECTOR (highest below the PROFESSOR floor) and DESIGNER (design-workshop tier) kept
- `test_permission_matrix.py::test_a_volunteer_may_not_open_an_interview_for_an_artisan_set_that_has_none`, 2 to 1: exhaustive variants: FIELD_CONTRIBUTOR (highest refused) kept
- `test_permission_matrix.py::test_admins_create_update_and_delete`, 4 to 2: exhaustive variants: MASTER_ADMIN dropped, ADMIN (lowest of the two) kept
- `test_permission_matrix.py::test_no_rank_below_admin_hands_a_recording_to_the_transcription_provider`, 9 to 1: exhaustive variants: 9 tiers cut to MINISTRY_ADMIN, the highest tier require_admin refuses
- `test_permission_matrix.py::test_no_role_below_the_content_admins_deletes`, 184 to 23: exhaustive variants: 8 tiers cut to REGIONAL_DIRECTOR (highest below CONTENT_ADMIN_ROLES); all 23 delete routes kept
- `test_permission_matrix.py::test_nobody_else_deletes_a_form`, 24 to 3: exhaustive variants: 8 tiers cut to REGIONAL_DIRECTOR (highest non-admin); all 3 routes kept, including DELETE /questionnaires/x1/questions/q1, now the only guard of that refusal after the qdr deletions (coordinator request)
- `test_permission_matrix.py::test_nobody_else_edits_a_comment`, 3 to 1: exhaustive variants: MASTER_ADMIN (highest tier, still not the author) kept
- `test_permission_matrix.py::test_nobody_else_edits_a_form`, 48 to 6: exhaustive variants: 8 tiers cut to REGIONAL_DIRECTOR (highest non-admin); all 6 edits kept, including PATCH /questionnaires/x1/sections/s1 {isActive: false}, now the only guard of that refusal after the qdr deletions (coordinator request)
- `test_permission_matrix.py::test_nobody_else_reuploads_a_forms_workbook`, 8 to 1: exhaustive variants: 8 tiers cut to REGIONAL_DIRECTOR (highest non-admin)
- `test_permission_matrix.py::test_nobody_outside_the_designer_set_writes_a_workshop`, 15 to 3: exhaustive variants: 5 tiers cut to PROFESSOR (highest rank refused); INSPECTOR on these doors stays in test_dw_inspector_scope_gate.py::test_an_inspector_is_refused_every_write_door_before_the_database
- `test_permission_matrix.py::test_nobody_who_may_hold_no_inspection_files_a_correction_suggestion`, 14 to 2: exhaustive variants: computed set of 7 tiers cut to REGIONAL_DIRECTOR, the highest tier outside INSPECTION_HOLDER_ROLES
- `test_permission_matrix.py::test_the_two_bottom_tiers_cannot_open_a_new_record`, 8 to 4: exhaustive variants: CROWDSOURCE_VOLUNTEER dropped, FIELD_CONTRIBUTOR (highest below the RESEARCHER floor) kept on every create route
- `test_platform_access_gate.py::test_every_existing_role_still_signs_in_after_the_migration`, 7 to 2: exhaustive variants: the grandfathering is one generic INSERT for every account plus one for the designer roster; ADMIN (who must get back in to admit the rest) and DESIGNER (second INSERT) kept; MASTER_ADMIN signs in by break-glass anyway
- `test_platform_access_gate.py::test_signing_in_at_any_other_role_puts_nobody_on_the_designer_roster`, 1 to 1: loop variants: 6 roles cut to ADMIN (a design-workshop role) and CROWDSOURCE_VOLUNTEER (not one)
- `test_revision_pii_redaction.py::test_a_client_blob_under_an_identity_key_cannot_smuggle_digits`, 6 to 4: exhaustive variants: the old/new placeholder branch, its near miss (extra key), the forged-placeholder near miss and the list-shaped blob (the only input that is not a dict) kept; the other two shapes fall into the same whole-mask branch
- `test_viewer_grant_role_gate.py::test_a_grant_is_not_honoured_once_the_account_leaves_the_workshop_roles`, 4 to 2: exhaustive variants: PROFESSOR (highest rank outside DESIGN_WORKSHOP_ROLES) and INSPECTOR kept

Helpers removed with their last user:

- `test_access_roster.py`: `world seed status rows and date rows, ANCHOR, DATE_ROW_SPECS`: seed rows unread since the first pass (only the two tied rows are read)
- `test_admin_serve_as.py`: `_grant _Delegate _serving, world seed purpose 'kept', REVIEWED rows, unfiled run_ladder/parity/listed reads and their seed rows`: helpers and seed data lost their last user (nothing read 'kept', 'listed' or 'parity'); speeds up the module fixture
- `test_directorate_tiers.py`: `DIRECTORATE, REVIEW_REACH rows for REGIONAL_DIRECTOR and MINISTRY_ADMIN`: lost their last user
- `test_dw_inspector_scope.py`: `ACCOUNTS professor selfinspector workedonit, self_made/worked_on seeds, STAGE_1`: seed rows and constant lost their last user
- `test_permission_matrix.py`: `ALL_ROLES DESIGNER_SET INSPECTION_HOLDERS CONTENT_ADMINS`: constants and design_workshop_inspectors import lost their last user
- `test_platform_access_gate.py`: `ACCOUNTS master researcher contributor barred masterBarred designerUnempanelled, REFUSED barred masterBarred, empanelled roster row`: seed rows lost their last user (six were already unread before this pass)
- `test_roster_and_version_live.py`: `env seed access/designer roster rows and two sign-in stamps with a sleep`: seed data unread since the first pass; removes a sleep
- `test_roster_filters.py`: `world seed cap-probe users, suspended and blank-institution rows, inspector_role_count`: seed rows unread since the first pass
- `test_viewer_grant_role_gate.py`: `_posts_held`: lost its last user

Kept although slow:

- `test_admin_serve_as.py`: module fixture seeds every record kind for the post-holder separation rules (KEEP 1); seed trimmed, the per-kind route wiring kept
- `test_platform_access_gate.py`: cited by its migration as the lock-out guard (KEEP 2); module fixture now seeds 12 accounts instead of 18

### Design workshop access, approvals, grants and oversight

Deleted tests:

`test_design_workshop_access_requests.py`

- `test_a_valid_code_is_not_what_lets_the_request_through`: only reads the request's source column; that a request admits nobody until granted is held by test_granting_a_request_puts_the_designer_on_the_workshop_for_real (404 before the grant)
- `test_a_designer_cannot_read_or_decide_the_queue`: same refusal as test_design_workshop_access_gate.py::test_only_an_admin_reads_or_decides_the_queue[DESIGNER], which runs without a database

`test_design_workshop_approvals.py`

- `test_an_approval_is_two_writes_guarded_on_status_round_and_what_was_read`: internal plan shape; the guarded write is held through the route by test_design_workshop_approvals_db.py (stale read, wrong round, not handed in, two approvals at once, one audit row)
- `test_the_migration_carries_its_checks_keys_and_indexes`: source-text read of a migration file; CI applies the migration to a fresh database and the approvals DB tests write those columns

`test_design_workshop_data.py`

- `test_an_unanswered_entity_yields_NO_ROW_rather_than_a_row_of_blanks`: export formatting detail (blank row vs no row); nothing is lost either way

`test_design_workshop_data_access.py`

- `test_the_new_capability_does_not_widen_the_designer_set`: constant-set pins; PROFESSOR refused by the designer gate is test_design_workshop_gate.py, the view set's edge is test_inspector_sits_below_the_view_set (highest refused) and test_exporting_is_strictly_narrower_than_viewing (PROFESSOR, lowest allowed)
- `test_the_taxonomy_is_hidden_from_an_account_that_may_not_read_it`: menu listing; the by-design-workshop tree checks scope.design_workshops itself before it reads anything
- `test_a_withheld_workbook_names_what_it_is_missing`: wording and layout of the withheld-sheet notice; the withholding itself is held by test_report_extras_withhold_design_workshops.py

`test_design_workshop_designer_scope.py`

- `test_the_allow_list_arm_of_the_rule_also_refuses_a_ticked_account`: create and PUT viewers share _assert_every_id_may_be_granted; the allow-list arm is held by test_design_workshop_viewers.py::test_an_account_the_allow_list_bars_is_neither_offered_nor_granted, create's use of the check by test_one_ineligible_id_anywhere_in_the_list_refuses_the_WHOLE_create
- `test_an_unticked_designer_cannot_LIST_the_workshop`: same scope as test_a_search_cannot_reach_past_the_scope; the unfiltered list's clause is held by test_design_workshop_designer_scope_gate.py::test_a_designer_gets_the_visibility_clause_in_the_query
- `test_an_unticked_designer_cannot_READ_the_workshop_by_id`: same 404 as test_design_workshop_viewers.py::test_a_colleague_with_no_grant_still_cannot_open_the_workshop
- `test_the_refusal_is_BYTE_IDENTICAL_to_an_id_that_does_not_exist`: same loader rule as test_design_workshop_designer_scope_gate.py::test_the_refusal_cannot_be_told_apart_from_a_workshop_that_does_not_exist, which runs without a database
- `test_mineOnly_is_not_a_way_around_the_scope`: same rule as test_design_workshop_designer_scope_gate.py::test_mineOnly_narrows_to_the_callers_OWN_and_does_not_fall_back_to_everything; the lead listing the workshop stays in test_ticking_two_designers_puts_BOTH_of_them_on_the_workshop
- `test_a_designer_off_the_workshop_cannot_reach_its_STAGES_either`: same loader as the PATCH and stage-save refusals in test_an_unticked_designer_cannot_adopt_anything_into_it

`test_design_workshop_designer_scope_gate.py`

- `test_every_named_designer_can_open_it_and_the_unnamed_one_cannot`: same as test_design_workshop_designer_scope.py::test_ticking_two_designers_puts_BOTH_of_them_on_the_workshop and test_design_workshop_viewers.py::test_a_colleague_with_no_grant_still_cannot_open_the_workshop on a real database
- `test_a_designer_removed_from_the_workshop_is_refused_again_immediately`: same as test_design_workshop_viewers.py::test_the_creator_keeps_their_own_workshop_when_the_viewer_set_is_emptied (the dropped viewer gets 404 at once)

`test_design_workshop_grant_concurrency.py`

- `test_a_redemption_does_not_resurrect_a_viewer_an_admin_has_removed`: cannot fail: the removed viewer is taken out of the fake before the redemption runs, so nothing in redeem can bring it back

`test_design_workshop_grant_tokens.py`

- `test_only_an_admin_may_print_a_card_for_more_than_one_person`: same mint_grant rule driven through the route by test_design_workshop_grant_gate.py::test_only_an_admin_may_ask_for_a_card_that_lets_more_than_one_person_in

`test_design_workshop_provisional_isolation.py`

- `test_a_stranger_has_no_foothold_and_no_grant`: the stranger is refused by test_may_capture_is_the_only_predicate_that_says_yes_to_a_foothold; a stranger with no rows returning None is trivial

`test_design_workshop_review_loop.py`

- `test_a_round_of_zero_is_refused_by_the_plan`: the database's DwInspectionFeedback_round_check (pinned by test_the_migration_matches_the_model) refuses the write anyway; the assertions are about the message's wording
- `test_the_enum_migrations_are_alter_type_only`: source-text read of applied migrations; CI's migrate deploy on a fresh database fails the same way if they change

`test_design_workshop_search_text.py`

- `test_media_references_never_reach_the_column`: search-quality detail; media ids are opaque, nothing private reaches the column
- `test_the_pehchan_carry_is_excluded_under_the_key_the_registry_actually_uses`: constant pin; artisanCardNo kept out of the text is asserted by test_a_participants_contact_details_are_never_searchable

`test_design_workshop_send_back_guard.py`

- `test_a_workshop_that_left_review_writes_nothing_and_is_answered_as_such`: mock-only: passes the fake's update count straight back
- `test_the_send_back_refuses_inside_the_transaction_so_the_suggestion_rolls_back_too`: source-text read (inspect.getsource)

`test_design_workshop_viewers.py`

- `test_the_put_replaces_the_whole_set_and_is_idempotent`: same replace-the-whole-set rule as test_the_creator_keeps_their_own_workshop_when_the_viewer_set_is_emptied, which also proves the dropped viewer loses the workshop

`test_design_workshops.py`

- `test_media_never_prints_as_text`: report display of a media cell; the ids are opaque and leak nothing
- `test_no_column_is_both_writable_and_refused`: constant-set invariant; the PATCH refusal is held by test_an_immutable_field_is_refused_by_name_and_nothing_beside_it_is_written
- `test_a_header_patch_cannot_make_a_decision_edge`: source-text read (inspect.getsource) plus the decision-edge loop already in test_design_workshop_review_loop.py::test_the_four_decision_edges_are_refused_to_a_header_patch
- `test_a_header_patch_cannot_archive_an_approved_report`: held by test_design_workshop_review_loop.py::test_approved_has_no_edge_a_header_patch_may_make (no patchable edge out of APPROVED) and the route freeze in test_design_workshop_approvals_db.py::test_an_approved_report_is_frozen_to_its_designers
- `test_a_field_the_body_never_mentions_is_not_in_the_write_at_all`: internal helper _header_patch_data; held through the route by test_an_edit_writes_what_it_names_and_leaves_everything_else_alone
- `test_an_explicit_null_survives_all_the_way_to_the_write`: internal helper _header_patch_data; held through the route by test_an_explicit_null_clears_the_stored_value_and_a_missing_key_does_not
- `test_the_immutable_refusal_names_every_field_it_objected_to_not_the_first`: Pydantic message wording and extra=forbid (framework); the refusal is held at the route by test_an_immutable_field_is_refused_by_name_and_nothing_beside_it_is_written
- `test_an_oversized_page_size_is_refused_rather_than_clamped`: framework behaviour (FastAPI Query bound); only the error code is at stake

`test_workshop_access_rerequest.py`

- `test_the_rerequest_no_longer_jumps_the_queue`: admin queue display order; the two kept tests hold the re-request's state and its audit trail

`test_workshop_access_scope.py`

- `test_a_pending_request_of_my_own_does_not_open_a_curated_workshop`: same only-GRANTED-opens branch as test_a_revoked_row_of_my_own_does_not_keep_a_curated_workshop_open
- `test_the_clause_excludes_by_id_and_is_sorted`: clause shape is held by test_a_view_only_grant_on_a_curated_workshop_is_not_reachable_for_a_save; the sort order is incidental

`test_workshop_creation_rights.py`

- `test_a_designer_may_not_open_a_workshop`: a lower case of the same floor as test_every_tier_below_the_ministry_is_refused
- `test_the_create_gate_is_wired_to_the_route`: source-text read (inspect.getsource); the route's gate is held by test_every_tier_below_the_ministry_is_refused[PROFESSOR]
- `test_the_design_workshop_create_gate_is_wired_to_its_route`: source-text read (inspect.getsource); the route's gate is held by test_a_designer_may_not_open_a_design_workshop

`test_workshop_oversight_reassignment.py`

- `test_the_reassignment_never_writes_the_officers_own_name_into_the_report`: the name write is move_the_leads_profile_onto_the_workshop with the officer as actor, asserted by test_naming_a_different_lead_in_the_set_moves_the_column_and_the_access_together
- `test_dropping_the_named_designer_while_others_remain_is_refused`: same refusal as test_workshop_oversight_unit.py::test_dropping_the_lead_while_others_remain_is_refused_and_writes_nothing, which runs without a database

`test_workshop_oversight_unit.py`

- `test_neither_predicate_admits_a_missing_user`: trivial None guard on set-membership predicates; every caller sits behind a signed-in dependency
- `test_a_designer_is_refused_the_officers_own_surface_and_an_admin_is_not`: assert_oversight_surface is may_hold_oversight plus a raise; the predicate and the holder set are held by test_exactly_the_roles_that_may_hold_a_slot_reach_the_officer_surface; the rest is wording
- `test_setting_both_capacities_at_once_is_one_transaction`: source-text read (inspect.getsource)
- `test_the_whole_team_write_never_replaces_the_viewer_set_wholesale`: source-text read (inspect.getsource); the outcome is held by test_workshop_oversight_reassignment.py (co-designer kept, removed rows named)
- `test_eligibility_is_asked_of_the_added_ids_and_never_of_the_removed_ones`: source-text read (inspect.getsource)
- `test_an_appointer_may_be_appointed_and_never_by_themselves`: constant-set pins plus self-appointment through the internal separation_refusals; self-appointment to all four posts is held at the routes by test_admin_serve_as.py::test_nobody_appoints_themselves_to_any_of_the_four_posts

Cases cut:

- `test_design_workshop_access_decide_guard.py::test_a_requester_who_became_an_admin_cannot_be_refused`, 2 to 1: exhaustive variants: ADMIN kept, the lowest tier that holds implicit access; MASTER_ADMIN takes the same branch
- `test_design_workshop_access_gate.py::test_a_bad_code_is_refused_before_the_database_is_asked_anything`, 3 to 1: exhaustive variants: the damaged check letters kept; the grammar variants are held by test_design_workshop_grant_tokens.py::test_a_damaged_or_foreign_card_is_refused_by_the_grammar_alone
- `test_design_workshop_access_gate.py::test_an_unknown_decision_is_refused_before_the_row_is_read`, 1 to 1: exhaustive variants: the loop over three tokens cut to PENDING, a real status that is not a decision
- `test_design_workshop_access_gate.py::test_only_an_admin_reads_or_decides_the_queue`, 8 to 4: exhaustive variants: four refused roles cut to DESIGNER (the requester) and PROFESSOR (the highest refused tier listed), both routes kept
- `test_design_workshop_approvals.py::test_approved_and_handed_on_are_frozen_and_a_legacy_submitted_is_not`, 1 to 1: exhaustive variants: the loop over five unfrozen statuses cut to NEEDS_REVISION, where a withdrawal lands
- `test_design_workshop_approvals.py::test_the_approving_authority_is_the_ministry_admin_and_the_master_admin_and_nobody_else`, 1 to 1: exhaustive variants: the loop over all 11 roles cut to REGIONAL_DIRECTOR refused, MINISTRY_ADMIN and MASTER_ADMIN allowed; the set pin and the ADMIN refusal stay
- `test_design_workshop_approvals_db.py::test_every_role_outside_the_authority_is_refused_every_route`, 6 to 2: exhaustive variants: six roles cut to ADMIN (the platform tier above the authority) and REGIONAL_DIRECTOR (just below); routes cut from six to the list and approve, every route's dependency is held by test_design_workshop_approvals.py::test_every_approvals_route_stands_behind_the_authority_and_the_literal_comes_first
- `test_design_workshop_approvals_db.py::test_hand_on_records_the_office_and_is_final_to_every_header_edit`, 1 to 1: exhaustive variants: three header-edit targets cut to ARCHIVED, the one edge a legacy SUBMITTED may still take
- `test_design_workshop_gate.py::test_everyone_else_is_refused_by_the_ROUTE_and_not_only_by_the_menu`, 4 to 2: exhaustive variants: four refused tiers cut to RESEARCHER (just below DESIGNER) and PROFESSOR (the higher tier a rank check would wrongly admit)
- `test_design_workshop_gate.py::test_nobody_else_may_start_one_and_a_DESIGNER_is_the_point`, 5 to 1: exhaustive variants: five refused tiers cut to PROFESSOR, the highest listed; DESIGNER refused at the create route is test_workshop_creation_rights.py::test_a_designer_may_not_open_a_design_workshop
- `test_design_workshop_grant_gate.py::test_a_card_for_a_record_with_no_membership_is_refused_from_the_body_alone`, 1 to 1: exhaustive variants: the loop over four record types cut to ARTISAN; every non-membership type takes the same branch
- `test_design_workshop_grant_gate.py::test_a_damaged_card_is_refused_before_the_database_is_asked_anything`, 3 to 1: exhaustive variants: one damaged card kept to prove the refusal comes before any database read; the grammar variants are test_design_workshop_grant_tokens.py::test_a_damaged_or_foreign_card_is_refused_by_the_grammar_alone
- `test_design_workshop_grant_gate.py::test_only_an_admin_may_ask_for_a_card_that_lets_more_than_one_person_in`, 9 to 2: exhaustive variants: three roles x three counts cut to PROFESSOR (highest refused listed) with maxUses 2 (the smallest multi-use) and None (unlimited)
- `test_design_workshop_grant_tokens.py::test_a_damaged_or_foreign_card_is_refused_by_the_grammar_alone`, 3 to 2: exhaustive variants: the damaged check and the never-synced LOCAL id kept; the empty string is the trivial case
- `test_design_workshop_review_loop.py::test_a_blank_note_is_refused`, 1 to 1: exhaustive variants: three blanks cut to whitespace only, the case that needs the strip
- `test_design_workshop_review_loop.py::test_can_edit_others_record_is_still_false_for_an_inspector`, 1 to 1: exhaustive variants: the loop over all 11 creator roles cut to CROWDSOURCE_VOLUNTEER, the lowest and most permissive; an inspector is below the PROFESSOR floor for every creator
- `test_design_workshop_viewers.py::test_an_account_the_allow_list_bars_is_neither_offered_nor_granted`, 2 to 1: exhaustive variants: one barred allow-list state (SUSPENDED) kept; REJECTED is the same set-membership refusal
- `test_design_workshop_viewers.py::test_an_id_postgres_cannot_hold_is_a_422_not_a_500`, 2 to 1: exhaustive variants: nul byte kept; the lone surrogate takes the same refusal
- `test_design_workshop_viewers.py::test_only_an_admin_may_administer_viewers`, 4 to 1: exhaustive variants: four non-admin accounts cut to PROFESSOR, the highest refused tier in the fixture; a granted colleague refused re-granting stays in test_a_grant_does_not_carry_the_power_to_re_grant
- `test_design_workshops.py::test_a_stored_non_finite_number_is_never_dressed_up_as_an_amount`, 3 to 1: exhaustive variants: the stored "nan" string kept; inf and a float nan take the same non-finite branch
- `test_design_workshops.py::test_emptying_a_not_null_column_is_a_422_naming_it_and_never_a_500`, 3 to 2: exhaustive variants: None (the NOT NULL write that would be a 500) and whitespace (needs the strip) kept; the empty string is between them
- `test_workshop_creation_rights.py::test_every_tier_below_the_ministry_is_refused`, 8 to 2: exhaustive variants: every tier below 48 cut to PROFESSOR (the edit gate's floor, the shipped regression) and REGIONAL_DIRECTOR (highest refused)
- `test_workshop_oversight_unit.py::test_a_workshop_whose_report_has_been_filed_refuses_a_designer_reassignment`, 5 to 2: exhaustive variants: every closed status cut to PRE_SUBMISSION (first closed state) and APPROVED; the other cases only vary the remedy wording
- `test_workshop_oversight_unit.py::test_an_author_cannot_supervise_the_workshop`, 2 to 1: exhaustive variants: the two authorship kinds come from a fake and only change the wording; DESIGNER_ACCESS kept
- `test_workshop_oversight_unit.py::test_exactly_a_ministry_admin_and_the_two_platform_tiers_may_assign`, 11 to 2: exhaustive variants: every role cut to REGIONAL_DIRECTOR refused and MINISTRY_ADMIN allowed
- `test_workshop_oversight_unit.py::test_exactly_the_roles_that_may_hold_a_slot_reach_the_officer_surface`, 11 to 2: exhaustive variants: every role cut to PROFESSOR refused and ASSISTANT_DIRECTOR allowed; the test still pins the whole holder set
- `test_workshop_oversight_unit.py::test_exactly_the_three_ministry_posts_are_officers`, 11 to 3: exhaustive variants: every role cut to PROFESSOR refused (just below), ASSISTANT_DIRECTOR allowed (lowest officer), ADMIN refused (just above)

Helpers removed with their last user:

- `test_design_workshop_approvals.py`: `MIGRATION`: constant lost its last user
- `test_design_workshop_designer_scope.py`: `NO_SUCH_WORKSHOP`: constant lost its last user
- `test_design_workshop_designer_scope_gate.py`: `CO`: constant lost its last user
- `test_design_workshop_grant_concurrency.py`: `CAROL_ID`: constant lost its last user
- `test_design_workshop_review_loop.py`: `ENUM_MIGRATIONS`: constant lost its last user (with the _statements helper)
- `test_workshop_creation_rights.py`: `WORKSHOP_CREATE_FLOOR`: constant lost its last user with the computed parameter list
- `test_workshop_oversight_unit.py`: `INSPECTABLE`: constant lost its last user
- `test_workshop_oversight_unit.py`: `_body_without_docstring`: lost its last user with the three source-text tests (and the ast, inspect, textwrap imports)

Kept although slow:

- `test_approval_sees_layer_and_section_changes.py`: both tests are the failing_first proofs sec-approval-sees-layer-and-section-changes; the 16 s is the module fixture (TestClient start-up, seeding, an AI layer), nothing to cut
- `test_design_workshop_approvals_db.py`: approve-as-admin journey on a real database (authority, rule seven, stale read, freeze, withdrawal, hand-on, audit rows, the race); 3.6 s is the module fixture
- `test_design_workshop_viewers.py`: grant security on a real database (no grant 404, grant reads and writes, no delete, no re-grant, eligibility, allow-list, questionnaire reach); 4.1 s is the module fixture seeding 23 accounts
- `test_workshop_oversight_reassignment.py`: the six left each write viewer rows or the cover name on a real database (access moved, co-designer kept, last designer off, blanked name not re-promoted, lead move, unfile deletes nothing); the per-test fixture seeds six accounts

### Designers, workshops and outcomes

Deleted tests:

`test_batch_timezone.py`

- `test_a_string_the_queue_cannot_use_is_refused`: internal helper is_valid_timezone is exercised through PUT /api/settings in test_an_unusable_timezone_is_refused_and_nothing_is_written ("IST"); the empty and path-like strings test ZoneInfo's own key checks

`test_designer_empanelment_auto.py`

- `test_signing_in_again_creates_nothing_and_moves_nothing`: one row per address is held by the stronger test_two_simultaneous_sign_ins_for_one_new_designer_leave_exactly_one_row; the row it re-read was auto-created, so no admin note was at stake
- `test_editing_a_barred_rows_role_to_designer_empanels_nobody`: same status != ACTIVE guard in _empanel_an_admitted_designer as test_editing_a_waiting_rows_role_to_designer_approves_nobody, which also proves the sign-in stays refused

`test_designer_prefill_workshop.py`

- `test_the_route_refuses_what_the_workshop_loader_refuses`: mock-only: patches load_workshop_or_404 to raise and asserts the route re-raises it

`test_designer_profile_location.py`

- `test_the_wire_body_still_carries_every_column_the_serializer_reads`: duplicate: the same PROFILE_FIELDS <= DesignerProfileUpdate.model_fields check is test_designer_prefill_contract.py::test_the_wire_body_accepts_every_column_the_prefill_reads; the experienceMonths membership is a constant
- `test_the_months_can_be_retracted_on_an_artisan_patch`: trivial constant: asserts experienceMonths is in _CLEARABLE_COLUMNS, then calls the generic clean_data that test_record_write_path.py and test_record_patch_clearing.py drive

`test_designer_roster.py`

- `test_an_active_roster_row_lets_a_designer_in`: an active row admitting a password sign-in is the 200 that ends test_suspending_a_row_ends_access_and_restoring_gives_it_back
- `test_a_suspended_designer_is_told_they_are_suspended`: same 403 SUSPENDED_DETAIL on the password path as test_suspending_a_row_ends_access_and_restoring_gives_it_back
- `test_a_designer_who_was_never_empanelled_is_empanelled_by_the_allow_list`: duplicate of test_designer_empanelment_auto.py::test_an_allow_listed_designer_with_no_empanelment_is_empanelled_at_sign_in (same sign-in, same row fields)
- `test_the_google_path_is_gated_too`: the Google path refusing a revoked row is test_a_revocation_is_not_walked_around_by_a_second_spelling here and the restore tests in test_designer_empanelment_auto.py
- `test_google_sign_in_without_a_roster_row_promotes_nobody`: variant of test_an_existing_account_below_designer_is_not_promoted_by_signing_in: a roster row does not promote, so no row cannot either
- `test_gmail_dots_are_not_part_of_the_address`: internal helper canonical_email: dots, plus tag and googlemail are canonicalised together through the route in test_adding_a_gmail_equivalent_address_is_a_409_that_says_so and test_an_aliased_sign_in_reaches_the_row_stored_as_the_mailbox
- `test_a_plus_tag_is_not_part_of_the_address`: internal helper canonical_email: plus tag covered by test_adding_a_gmail_equivalent_address_is_a_409_that_says_so (cl.ash+desk@googlemail.com)
- `test_googlemail_is_gmail`: internal helper canonical_email: googlemail covered by test_an_aliased_sign_in_reaches_the_row_stored_as_the_mailbox and the 409 test

`test_designer_roster_names.py`

- `test_a_suspended_empanelment_is_still_never_revived_by_the_name_carrying_path`: same existing-row return in ensure_empanelled as test_designer_empanelment_auto.py::test_a_revoked_empanelment_is_never_revived_by_signing_in, which also checks the 403 and the admin's note

`test_interview_version.py`

- `test_the_interview_route_asks_then_claims_before_any_other_write`: source-text read of routes/questionnaire.py; the claim itself is held by test_a_claim_moves_the_version_only_while_it_still_holds_the_value_read and test_a_lost_claim_is_the_same_409_as_a_stale_precondition

`test_session_details_version_db.py`

- `test_a_stale_edit_of_another_field_is_refused_only_on_the_field_it_changes`: first half of test_record_by_follows_the_session_and_a_stale_switch_is_refused_only_on_record_by: a note edit, then a stale edit of another field refused with a diff naming only that field

`test_workshop_copy.py`

- `test_unconfirmed_copied_text_does_not_count_toward_completeness`: same rule at the route in test_a_verified_copy_is_marked_and_not_counted, which reads the copied field as missing and the typed one as present

`test_workshop_designer_naming.py`

- `test_naming_a_designer_copies_THEIR_profile_and_never_asks_about_the_admin`: same rule at the route in test_designer_roster.py::test_a_workshop_opened_for_a_NAMED_designer_carries_the_DESIGNERS_details, which also reads the promoted designerName column back
- `test_the_create_route_settles_eligibility_BEFORE_it_writes_the_workshop_row`: source-text read (inspect.getsource); the behaviour is held by test_designer_roster.py::test_naming_a_designer_the_roster_no_longer_admits_refuses_the_WHOLE_create
- `test_the_grant_loop_adds_and_can_never_REPLACE`: source-text read (inspect.getsource); test_a_grant_that_fails_PART_WAY_does_not_pretend_the_create_succeeded patches add_one_viewer and sees the first id written, which a replace-based loop would not do

`test_workshop_inference.py`

- `test_no_evidence_anywhere_is_reported_as_such_and_never_guessed`: same no-evidence return of decide() as test_a_record_captured_after_the_workshop_ended_stays_unmapped (every rung empty)

`test_workshop_transcripts.py`

- `test_a_verhoeff_invalid_candidate_is_rejected`: internal helper aadhaar_candidates is exercised through result_from_reply in test_result_from_reply_keeps_only_checksum_valid_numbers_and_masks_them, which rejects the same broken number
- `test_a_verhoeff_valid_candidate_is_returned`: internal helper aadhaar_candidates: the valid number is accepted and masked through result_from_reply in test_result_from_reply_keeps_only_checksum_valid_numbers_and_masks_them

`test_workshop_types.py`

- `test_a_designer_may_not_create_a_type_and_is_refused_by_the_SERVER`: exhaustive variants: test_a_professor_outranks_a_designer_and_is_still_refused refuses the create at the higher tier

Cases cut:

- `test_designer_profile_location.py::test_a_month_outside_the_band_is_a_422_naming_the_field`, 3 to 2: exhaustive variants: 99 dropped; 12 (one above the band) and -1 (one below) are the edges
- `test_dw_outcomes_db.py::test_the_designer_records_outcomes_on_an_approved_workshop_and_an_overseeing_officer_only_reads`, 1 to 1: exhaustive variants: tile-filter loop 6 to 3, one per branch of dw_outcome_tiles.register_filter (outcomesIncome for the _LATEST_TESTS lambdas, outcomesEvents, outcomesOverdue)
- `test_workshop_analytics.py::test_everyone_below_admin_is_refused_by_the_ROUTE_and_not_only_by_the_menu`, 7 to 1: exhaustive variants: 7 roles cut to ASSISTANT_DIRECTOR, the highest rank outside ANALYTICS_READ_ROLES; REGIONAL_DIRECTOR (lowest allowed) is read in test_a_regional_director_reads_only_their_posted_workshops
- `test_workshop_code_check_port.py::test_the_check_matches_the_browsers_own_vectors`, 1 to 1: exhaustive variants: literal vector loop 6 to 3 (the card vector the web and Android fixtures use, the same id under the A kind, and the empty prefix that pins the FNV seed); code_check has no branch
- `test_workshop_scope.py::test_an_unsatisfiable_scope_narrows_to_nothing_rather_than_quietly_widening_to_everything`, 1 to 1: exhaustive variants: first bucket loop 7 to 5 (artisans, crafts and tools each have their own empty-scope return; media shares the plain clause with products, self the workshop-table clause with workshops); second loop 2 to 1 (self is the same workshop-table clause)
- `test_workshop_trash_listing.py::test_only_an_admin_may_ask_for_deleted_workshops`, 12 to 2: exhaustive variants: 6 tiers x 2 flags cut to PROFESSOR (highest refused tier the list held) x both flags (each side of the OR in the gate); REGIONAL_DIRECTOR, the true edge below CONTENT_ADMIN_ROLES, is not in the list (see notes)
- `test_workshop_types.py::test_a_malformed_key_is_refused_with_a_sentence_a_person_can_act_on`, 1 to 1: exhaustive variants: bad-key loop 4 to 2 (camelCase and a leading digit; the space and hyphen spellings fail the same pattern)

Helpers removed with their last user:

- `test_batch_timezone.py`: `_host_has_tz_database HAS_TZDATA _resolvable`: helpers and the ZoneInfo and app_settings imports lost their last user
- `test_designer_roster_names.py`: `ROSTER_OWN_NAME`: constant lost its last user
- `test_workshop_designer_naming.py`: `_every_seeded_value`: helper lost its last user

Kept although slow:

- `test_dw_review_aids_db.py::test_the_snapshot_purge_reaches_past_any_batch_of_deleted_workshops`: seeds 520 deleted workshops so the purge must cross a 500-row batch; the size is the regression, it cannot shrink without rewriting the test

### Stages, custom sections, ratings, reviews and tasks

Deleted files:

- `test_review_note_triggers.py`: mock-only: every collaborator of the send-back route is stubbed and the one assertion is that the notify stub was not called; a stray e-mail is not security, data or contract (1 cases)
- `test_task_option_pickers.py`: listing UX, not a permission: self-assignment is refused at the write and tested there (test_task_batch_round_trips.py, the admin in the batch); the 12-account fixture was the file's 2.4 s (1 cases)

Deleted tests:

`test_custom_sections.py`

- `test_the_collection_sweep_can_never_reach_the_custom_row`: strict subset of test_the_reserved_key_cannot_be_a_registry_entity_or_a_designers_own, which asserts no entity of any cardinality carries the key
- `test_a_required_field_must_be_basic_tier`: same refusal at the route: test_custom_sections_endpoints.py::test_a_definition_this_server_refuses_is_a_422_naming_every_problem_and_writes_nothing (mustFill); the allowed side is the BASIC required field the every-type test stores
- `test_two_custom_fields_on_one_stage_may_not_share_a_label`: copy rule with no data at stake (two labels alike); keys stay unique by test_two_fields_may_not_share_a_key_even_in_different_sections
- `test_a_section_must_name_a_real_stage`: no data at stake: a section on an unknown stage collects nothing
- `test_a_choice_needs_at_least_two_options_and_a_non_choice_needs_none`: same refusal at the route: test_custom_sections_endpoints.py::test_a_definition_this_server_refuses_is_a_422_naming_every_problem_and_writes_nothing (onlyOne); a stray option list on a text field stores nothing wrong
- `test_a_bound_that_would_never_be_checked_is_refused_rather_than_stored`: no data at stake: an inert bound on a text field changes no answer
- `test_rewriting_the_label_of_an_answered_field_supersedes_it`: same rule at the route against the table: test_custom_sections_endpoints.py::test_rewording_an_answered_field_supersedes_it_under_a_new_key
- `test_an_answered_custom_field_reaches_the_document_under_its_own_label`: internal helper covered through the public path: test_a_designers_question_survives_a_round_trip_and_reaches_a_built_report

`test_custom_sections_endpoints.py`

- `test_the_exact_body_that_answered_500_for_the_life_of_this_endpoint_now_saves`: regression already caught: test_a_definition_of_every_one_of_the_twelve_field_types_is_stored_as_it_was_sent sends option-less fields the same way and reads the rows back

`test_design_ratings.py`

- `test_a_peer_gets_only_their_own_row_out_of_the_ledger`: same rule at the route: test_design_ratings_api.py::test_a_peer_is_sent_the_average_and_their_own_row_and_no_other_row
- `test_the_same_capture_arriving_twice_writes_nothing`: same rule at the route: test_design_ratings_api.py::test_a_rating_round_trips_and_a_repeated_capture_writes_nothing
- `test_a_replay_carrying_a_stale_score_does_not_overwrite_the_amendment`: same rule at the route: test_design_ratings_api.py::test_a_stale_delivery_does_not_undo_an_amendment
- `test_a_rating_with_no_reviewer_is_refused`: internal guard no public path can reach: the route always passes the signed-in user's id

`test_design_ratings_api.py`

- `test_an_unrelated_designer_cannot_read_a_peer_rounds_ledger`: duplicate: the identical request is the first half of test_the_pool_being_open_on_a_piece_does_not_open_the_workshop
- `test_an_anonymous_caller_reaches_nothing`: same rule for every route: test_anonymous_route_sweep.py

`test_process_product_cascade.py`

- `test_a_process_belonging_to_another_product_is_not_offered`: covered: test_the_process_list_holds_only_the_chosen_products_processes asserts the exact list, which already leaves the other product's process out

`test_process_refusal_leaves_no_revision.py`

- `test_a_refused_step_deletion_names_nobody_as_an_editor`: covered: test_a_refused_step_deletion_writes_no_revision_for_the_field_it_also_carried asserts no revision at all (stronger), test_process_step_authorization.py::test_a_stranger_cannot_empty_the_step_list_of_a_process_they_did_not_create the empty-list refusal

`test_process_step_authorization.py`

- `test_a_stranger_cannot_delete_one_step_through_the_form_either`: same refusal: test_process_refusal_leaves_no_revision.py::test_a_refused_step_deletion_writes_no_revision_for_the_field_it_also_carried deletes one step as a stranger and checks the steps survive
- `test_a_refused_step_deletion_does_not_leave_the_field_half_saved`: duplicate: identical request and assertions in test_process_refusal_leaves_no_revision.py::test_a_refused_step_deletion_writes_no_revision_for_the_field_it_also_carried, which also checks no revision

`test_review_rating_ledger.py`

- `test_one_person_cannot_file_five_ratings_of_the_same_thing_in_one_round`: source-text read: greps schema.prisma and migration.sql for the unique index
- `test_the_reviewer_is_a_real_account_that_cannot_be_deleted_out_from_under_the_row`: source-text read: greps schema.prisma and migration.sql for ON DELETE RESTRICT
- `test_the_two_parents_cascade_and_the_soft_delete_is_why_that_is_safe`: source-text read: greps schema.prisma and every app/*.py for a hard delete

`test_stage_assist.py`

- `test_an_absence_lowers_days_attended_and_the_completion_count`: same counts through the stage save on a database: test_a_roster_save_stores_its_counts_over_whatever_was_typed (Asha's absence gives 4 days and 2 of 3 completed)
- `test_the_assist_route_answers_every_stage_and_refuses_an_unknown_one`: a constant suggestion and a 404 for an unknown stage; the assist route's happy path is in test_a_roster_save_stores_its_counts_over_whatever_was_typed

`test_stage_schema.py`

- `test_entity_keys_are_globally_unique`: same rule: validate_registry reports a duplicate entity key, asserted by test_registry_is_sound
- `test_only_basic_fields_are_required`: same rule: validate_registry reports a required non-BASIC field, asserted by test_registry_is_sound
- `test_participant_email_is_bounded`: declared-constant check (max_length 254); the max_length refusal itself is test_max_length_is_enforced

`test_stage_version_guard.py`

- `test_a_winner_that_stored_something_else_is_refused_rather_than_overwritten`: internal helper (_settle_version_conflicts) covered through the route: test_a_second_writer_in_the_window_is_refused_rather_than_overwritten keeps the other writer's answer
- `test_one_contested_row_does_not_take_its_siblings_with_it`: internal helper covered through the route: test_a_second_writer_in_the_window_is_refused_rather_than_overwritten saves the sibling row
- `test_a_save_that_planned_nothing_does_not_resubmit`: trivial: _content_changed of three empty lists
- `test_a_replayed_identical_payload_does_not_resubmit`: internal helper covered through save_stage on a database: test_save_stage_resubmission.py::test_a_save_that_changed_nothing_does_not_spend_a_round

`test_task_authority.py`

- `test_a_stranger_admin_cannot_cancel_another_admins_task`: same refusal branch as test_a_stranger_admin_cannot_reassign_another_admins_task (a non-creator, non-assignee caller is refused before any field is read); cancelling by a non-manager is also refused in test_task_authority_after_demotion.py

`test_tier2_gates.py`

- `test_a_fully_spent_allowance_really_is_refused_for_a_dictation`: same rule at its boundary: test_dictation_consent_and_cap.py asserts cap_refusal for 39 of 40 (allowed) and 40 of 40 (refused)

Cases cut:

- `test_custom_sections.py::test_media_rich_text_references_and_coordinates_are_refused_in_v1`, 3 to 1: exhaustive variants: one check of membership in V1_FIELD_TYPES; kept the media type
- `test_design_ratings.py::test_a_name_is_never_shown_to_somebody_who_may_not_read_the_ledger`, 160 to 2: exhaustive variants: matrix cut to the two in-round non-ledger readers (peer member, stranger in an opened pool)
- `test_design_ratings.py::test_a_piece_still_in_peer_review_admits_nobody_new_to_the_pool`, 160 to 3: exhaustive variants: matrix cut to unopened pool: stranger designer refused, member and admin admitted
- `test_design_ratings.py::test_a_score_outside_the_scale_is_refused`, 3 to 1: exhaustive variants: MIN_SCORE-1 and 0 were the same value; kept the edge below the scale
- `test_design_ratings.py::test_may_rate_never_exceeds_being_in_the_round`, 160 to 2: exhaustive variants: matrix cut to non-member refused and member allowed; the author refusal is test_a_designer_may_not_rate_their_own_prototype
- `test_design_ratings.py::test_no_role_outside_the_design_workshop_set_is_given_anything`, 160 to 1: exhaustive variants: 160-case role x member x own x runs x round x opened matrix cut to PROFESSOR (highest rank outside the design set) holding every other grant
- `test_design_ratings.py::test_the_ledger_is_exactly_admins_and_the_records_own_author`, 160 to 3: exhaustive variants: matrix cut to member peer refused, workshop runner allowed, admin with no tie allowed
- `test_design_ratings_api.py::test_a_researchers_viewer_grant_does_not_admit_them_to_this_surface`, 1 to 1: loop variants: 2 pieces x 2 rounds cut to the opened piece in both rounds
- `test_design_ratings_api.py::test_an_unfinished_prototype_has_no_pool_round_for_a_stranger`, 1 to 1: loop variants: two unopened prototypes were the same case; one kept
- `test_review_edit_authority.py::test_a_reviewer_below_professor_is_refused_before_anything_is_written`, 2 to 1: exhaustive variants: kept RESEARCHER, the higher of the two sub-floor roles
- `test_review_edit_authority.py::test_the_edit_route_admits_exactly_who_may_edit_others_work`, 121 to 3: exhaustive variants: 11 x 11 role matrix cut to INSPECTOR (highest rank below the PROFESSOR floor) refused, PROFESSOR over INSPECTOR (lowest allowed) and the MASTER_ADMIN bypass; the peer refusal is test_a_professor_may_not_rewrite_a_peers_record
- `test_stage_schema.py::test_a_number_that_is_not_a_number_is_refused`, 9 to 2: exhaustive variants: MONEY, DECIMAL and PERCENT share one isfinite branch and float nan is stringified like "NaN"; kept MONEY with NaN and -Infinity
- `test_stage_schema.py::test_the_capped_motif_galleries_refuse_the_twenty_sixth_photograph`, 1 to 1: loop variants: three galleries share one max_items check; the other two entries were declared-constant checks
- `test_task_batch_round_trips.py::test_the_bulk_check_answers_exactly_as_the_per_assignee_one`, 9 to 3: exhaustive variants: kept an allowed batch, self inside a batch (422) and an equal-tier peer (403); the ghost and error-order permutations went

Helpers removed with their last user:

- `test_review_rating_ledger.py`: `_prisma_model_block`: lost its last user (with SCHEMA_PRISMA, APP and the re / RATING_TABLE imports)

Kept although slow:

- `test_custom_sections_endpoints.py`: the six left each send a real request and read the rows back from Postgres (stored as sent, superseded, retired, refused writes nothing, stale digest, bad digest); the cost is the per-test workshop and grant
- `test_save_stage_resubmission.py`: each test is a different write of the review header on a real database (officer, designer resubmission, no-op replay, the race); the cost is the per-test three-account seed

### Annual plan, sanction orders, ministry exports, badges, digests, notifications and usage

Deleted tests:

`test_annual_plan_gate.py`

- `test_a_user_with_no_role_at_all_is_refused`: same has_rank fallback as test_sanction_order_gate.py::test_an_account_with_no_role_at_all_is_refused (None, empty and unknown role)

`test_annual_plan_promotion.py`

- `test_the_promote_body_is_bounded_exactly_as_the_create_body_is`: compares Pydantic max_length constants of two schemas (constants and framework metadata)
- `test_a_promoted_row_cannot_be_promoted_twice`: same outcome as test_a_second_promotion_that_slips_past_the_check_creates_no_orphan_workshop: the compare-and-set refuses a second promotion with 409 and no orphan even when the first check is bypassed; its plan row and the unused platform-admin seed went with it

`test_annual_plan_regional_scope.py`

- `test_the_national_acts_stay_the_managers`: same rule at two layers: these routes carry require_annual_plan_manager (pinned by test_annual_plan_routes.py) and REGIONAL_DIRECTOR refused is the unit boundary in test_annual_plan_gate.py; the five refused calls went from the fixture
- `test_only_a_manager_reads_or_assigns_the_scope`: same rule at two layers as above (the /regional-directors routes carry the manager gate); the directors and assign calls, and the unasserted manager assign calls and state read-back, went from the fixture

`test_annual_plan_routes.py`

- `test_every_reader_arm_narrows_to_the_callers_scope`: inspect.getsource substrings (source-text); the scope is driven at the routes by test_annual_plan_regional_scope.py (own states only, other states 404, no state sees nothing)
- `test_the_upload_refuses_to_withdraw_from_a_sheet_that_declares_itself_filtered`: inspect.getsource substrings and index order of upload_annual_plan (source-text)
- `test_the_upload_never_writes_to_the_design_workshop_table`: inspect.getsource substring sweep of apply_parsed_plan (source-text); the plan-is-not-a-workshop boundary is asserted through the routes by test_annual_plan_is_not_a_workshop.py

`test_feedback_reports.py`

- `test_a_kind_is_required`: variant of the unknown-kind refusal above: an empty kind is one more value outside the same enum check
- `test_deciding_a_report_that_no_longer_exists_is_a_404_and_writes_nothing`: trivial branch: a missing row is a 404 and there is nothing to write

`test_mailer.py`

- `test_sending_without_mail_configured_refuses_before_ses`: trivial branch on mail_from_address plus a fake-SES call count (mock-only); an unset sender is refused by SES anyway and the outbox keeps the row
- `test_a_password_message_without_its_link_cannot_be_rendered`: trivial guard raising on a missing secret; no data, security or contract effect (a link-less mail leaks nothing)

`test_ministry_dashboard_gate.py`

- `test_the_register_export_reads_no_stage_content`: inspect.getsource substring sweep of the export route (source-text)
- `test_the_beneficiary_export_is_the_shared_one_and_masks_by_construction`: route-table shape plus read_text of record_fields.py (source-text); the masked Aadhaar on /api/export/artisans.csv is driven by test_aadhaar_fingerprint.py
- `test_the_people_registers_are_reads_behind_the_gate_with_no_id_segment`: same gate and GET-only check as test_every_route_on_the_prefix_carries_the_gate, plus route-path shape
- `test_the_people_registers_widen_no_gate_and_grow_no_rank_floor`: ast.unparse of route source searched for names (source-text)
- `test_the_people_registers_compose_the_scope_under_and_and_never_beside_the_search`: ast.unparse of route source searched for names (source-text)
- `test_the_envelope_keys_are_pinned_so_a_people_list_cannot_lose_its_disclosures`: keys read from the source AST of _people_envelope (source-text, structure)
- `test_the_withheld_accounts_are_counted_and_the_count_is_on_the_wire`: ast.unparse of route source searched for names (source-text); is_withheld_person itself stays in test_no_people_register_names_a_privileged_account

`test_ministry_exports_routes.py`

- `test_a_link_is_refused_before_ready`: state-check variant of the download link; the link journey is test_a_link_is_short_lived_and_logged and its failure path test_a_link_to_a_removed_file_is_gone

`test_ministry_pack_sheets.py`

- `test_the_workbook_opens_cleanly_with_summary_first`: XML parts parse and text-not-formula are build_report_workbook's, held by test_xlsx_report.py (test_every_xml_part_parses, test_no_text_cell_was_written_as_a_formula); Summary-first and no Overview is sheet layout

`test_notifications_api.py`

- `test_unread_paging_survives_opening_the_last_notice_shown`: same scenario at two layers: test_notifications_db.py::test_unread_only_paging_after_a_mark_keeps_the_next_older_notice drives it on Postgres, and the fake table here sorts rows itself so it cannot see a query-order bug

`test_notify_mailer.py`

- `test_each_preference_governs_its_own_kinds`: constant pinning: reads four entries of the PREFERENCE_FOR_KIND map back; the email_outbox import went with it

`test_public_census.py`

- `test_the_census_asks_for_no_token`: route-table shape (the route has no dependencies); a census that needed a token protects nothing, and every other test here reaches it without one; its _mounted_routes helper went with it
- `test_every_published_count_is_a_plain_integer`: type of a count() result (trivial); the frozen-shape and no-identifying-key tests hold the public payload

`test_sanction_officer_cannot_author_own_workshop.py`

- `test_an_admin_who_records_an_order_is_refused_by_the_same_clause`: another role above the same has_rank floor through the same clause (variant of the test above)

`test_sanction_order_designer_eligibility.py`

- `test_an_officer_may_not_name_their_own_address`: same refusal at the route: test_sanction_orders.py::test_an_officer_may_not_record_an_order_naming_their_own_mailbox also proves nothing was written; the alias case stays here
- `test_a_second_sanction_order_for_the_same_designer_appends_rather_than_replaces`: same append at the route: test_sanction_orders.py::test_a_sanction_order_does_not_overwrite_an_administrators_allow_list_decision reads back the admin note followed by the machine note; OTHER_NOTE went with it

`test_sanction_order_gate.py`

- `test_only_a_content_admin_deletes_a_sanction_order_and_never_a_linked_one`: route-table shape and inspect.getsource substrings of delete_sanction_order (banned kinds); the recorder gate on the DELETE route stays pinned by test_every_route_on_the_prefix_carries_the_sanction_gate_read_included
- `test_every_house_style_of_one_number_normalises_to_one_key`: same behaviour at two layers: test_sanction_orders.py::test_three_spellings_of_one_number_are_one_order sends a restyled number and gets the 409, which also fails if the route stops keying on the normalised number
- `test_the_designer_directory_offers_no_admin_account_to_an_officer`: asserts the where clause a fake db.user.find_many was called with plus an inspect.getsource substring of the route (mock-only and source-text)
- `test_the_five_standing_refusals_are_never_offered_for_confirmation`: inspect.getsource substrings of sanction_import (source-text)

`test_sanction_orders.py`

- `test_the_amount_never_reaches_the_wire_as_a_float`: same contract as test_the_amount_round_trips_exactly_at_the_top_of_the_column, whose string equality on the response fails if the amount is sent as a JSON number
- `test_the_reissue_arm_refuses_an_account_this_register_did_not_create`: same refusal as test_sanction_reissue_codesigner.py::test_an_account_the_order_did_not_create_gets_nothing (one accountCreated check after the target is picked); its throttled account and ISSUE_BUDGET token seed went with it
- `test_a_designer_may_not_record_a_sanction_order`: same rule at two layers: test_sanction_order_gate.py unit floor (PROFESSOR refused, ASSISTANT_DIRECTOR allowed) plus the every-route recorder-gate check; its DESIGNER seed went with it

`test_sanction_orders_xlsx.py`

- `test_a_sheet_with_the_headings_and_no_rows_is_refused_whole`: an empty sheet writes nothing either way; only the refusal sentence is asserted (copy)

`test_sanction_reissue_codesigner.py`

- `test_a_tier_below_the_register_is_refused`: same rule at two layers: the reissue route carries require_sanction_recorder (pinned by test_sanction_order_gate.py every-route check) and the floor is unit-tested at its boundary; the unasserted co1 reissues by every tier, the lead-default and stranger calls, the co1 issuer read and the rd/admin/designer/inspector users went with it
- `test_the_master_mailbox_refusal_is_asked_of_the_named_designer`: inspect.getsource substring and index order of reissue_credential_link (source-text)

`test_weekly_digest_db.py`

- `test_the_kill_switch_sends_nothing`: trivial branch: the switch is a one-line early return in run_weekly_digests; an ops toggle, not security, consent or data integrity

`test_weekly_digest_unit.py`

- `test_the_kill_switch_beats_force`: trivial branch: the same one-line early return (it runs before force is read), checked without the database; deleted with the DB twin so DR and FR match (FR had only the DB one)

Cases cut:

- `test_annual_plan_gate.py::test_every_tier_below_the_ministry_administrator_is_refused`, 8 to 1: exhaustive variants: computed sweep of every rank below 48 cut to REGIONAL_DIRECTOR, the highest tier refused (it is also the one tier the reader rule lets in)
- `test_annual_plan_gate.py::test_the_ministry_administrator_and_above_manage_the_plan`, 3 to 1: exhaustive variants: rank floor has_rank(MINISTRY_ADMIN); MINISTRY_ADMIN, ADMIN, MASTER_ADMIN cut to MINISTRY_ADMIN, the lowest tier allowed
- `test_annual_plan_promotion.py::test_the_promote_body_bounds_the_template_id_to_the_same_closed_set_the_create_body_does`, 1 to 1: loop variants: four bad template ids cut to the near-miss DCH_STANDRD
- `test_annual_plan_regional_scope.py::test_tiers_outside_the_plan_are_refused_every_arm`, 2 to 1: exhaustive variants: ASSISTANT_DIRECTOR (highest tier below the regional director the reader rule admits) and DESIGNER cut to ASSISTANT_DIRECTOR; the DESIGNER user and its six calls went from the fixture
- `test_annual_plan_xlsx.py::test_a_plan_year_outside_the_bound_is_refused_with_the_number_in_the_sentence`, 3 to 2: exhaustive variants: 17, 1899, 2500 cut to 1899 and 2500, one each side of MIN_PLAN_YEAR 2000 / MAX_PLAN_YEAR 2100
- `test_annual_plan_xlsx.py::test_two_years_that_are_not_one_financial_year_are_refused`, 2 to 1: exhaustive variants: two malformed financial years cut to 2026-29
- `test_badges.py::test_each_member_is_its_old_body_exactly_when_its_guard_admits_the_caller`, 11 to 3: exhaustive variants: every role cut to the guard edges: ASSISTANT_DIRECTOR (lowest sanction recorder, no access or approval), MINISTRY_ADMIN (approval yes, access no), ADMIN (access yes, approval no, the hole in APPROVAL_AUTHORITY_ROLES); RESEARCHER with nothing is test_an_unentitled_caller_gets_null_members_and_no_refusal; the contract keys still come from shared/badges-contract.json
- `test_mailer.py::test_reserved_addresses_are_recognised`, 3 to 2: exhaustive variants: admin@example.com is covered by the padded trailing-dot spelling of the same domain; kept that and the .example TLD
- `test_ministry_dashboard_gate.py::test_no_people_register_names_a_privileged_account`, 1 to 1: exhaustive variants: loop over every role cut to MINISTRY_ADMIN (highest not withheld) and ADMIN (lowest withheld); the two set equalities stay
- `test_ministry_dashboard_gate.py::test_the_audience_is_the_four_posts_and_nobody_else`, 1 to 1: exhaustive variants: the every-tier table (and its every-tier completeness check) cut to the fail-open edges of the set: PROFESSOR refused, ASSISTANT_DIRECTOR allowed, ADMIN refused (the hole); None stays
- `test_ministry_exports_routes.py::test_an_ineligible_account_or_unknown_scheme_is_refused`, 1 to 1: exhaustive variants: recipient loop of ASSISTANT_DIRECTOR, DESIGNER, barred cut to ASSISTANT_DIRECTOR (role outside the set) and barred (suspended roster); PROFESSOR and DESIGNER users no longer seeded
- `test_ministry_exports_routes.py::test_every_route_is_a_404_while_the_switch_is_off`, 1 to 1: exhaustive variants: one switch check in require_ministry_export_manager guards every route; 4 GET routes in the loop cut to /packs (the POST and /api/features assertions stay)
- `test_ministry_exports_routes.py::test_everyone_else_is_refused_with_the_shared_sentence`, 4 to 1: exhaustive variants: 4 refused roles cut to REGIONAL_DIRECTOR, the highest tier outside the MINISTRY_ADMIN/ADMIN/MASTER_ADMIN set; MINISTRY_ADMIN allowed is driven by the generate test; each case cost ~1.6 s of function-scoped setup
- `test_sanction_import.py::test_a_standing_refusal_refuses_the_row_and_asks_nothing`, 4 to 1: exhaustive variants: the four sentences come from the fake verdict and take one code path (refusal present, row refused, no question); cut to the barred-address sentence
- `test_sanction_import.py::test_the_master_admins_mailbox_is_refused_by_the_real_verdict_and_never_confirmed`, 3 to 1: exhaustive variants: spelling folding is the shared designer_standing_verdict, swept at the create route by test_sanction_orders.py::test_no_order_names_any_spelling_of_the_master_admins_mailbox; kept the +tag googlemail spelling here
- `test_sanction_officer_cannot_author_own_workshop.py::test_every_tier_that_can_record_an_order_is_refused_the_write`, 3 to 1: exhaustive variants: the guard is has_rank(ASSISTANT_DIRECTOR) plus creator and order-recorder equality; AD, RD, MA cut to ASSISTANT_DIRECTOR, the floor
- `test_sanction_order_designer_eligibility.py::test_a_tier_above_designer_is_never_lowered`, 3 to 1: exhaustive variants: one rank >= DESIGNER test; ADMIN, MASTER_ADMIN, MINISTRY_ADMIN cut to MINISTRY_ADMIN, the lowest listed
- `test_sanction_order_designer_eligibility.py::test_no_link_is_reissued_for_an_account_on_the_master_admins_mailbox`, 2 to 1: exhaustive variants: exact and dotless+tag spellings of one folding rule; kept the dotless+tag one
- `test_sanction_order_designer_eligibility.py::test_the_refusal_agrees_with_the_predicate_that_actually_decides_access`, 1 to 1: exhaustive variants: loop over all 11 roles cut to the edges of the refused band (ranks above DESIGNER outside DESIGN_WORKSHOP_ROLES): RESEARCHER (below the floor, lifted), INSPECTOR (lowest refused), PROFESSOR (highest refused), ASSISTANT_DIRECTOR (runs again)
- `test_sanction_order_gate.py::test_the_floor_is_assistant_director_and_every_tier_below_it_is_refused`, 1 to 1: exhaustive variants: the rule is has_rank(ASSISTANT_DIRECTOR); every-tier sets (and the every-tier completeness check) cut to ASSISTANT_DIRECTOR allowed and PROFESSOR, the highest tier refused
- `test_sanction_orders.py::test_a_barred_address_is_refused_and_the_decision_still_stands`, 2 to 1: exhaustive variants: REJECTED and SUSPENDED are the one access_roster.BARRED membership test; cut to SUSPENDED (its body no longer posted for REJECTED)
- `test_sanction_orders.py::test_a_zero_or_negative_amount_is_refused_at_the_door`, 3 to 1: exhaustive variants: one gt-zero rule; 0, 0.00, -1.00 cut to the boundary 0.00 (the CHECK constraint test still covers the table)
- `test_sanction_orders.py::test_an_account_that_cannot_run_a_workshop_is_refused_before_anything_is_written`, 2 to 1: exhaustive variants: INSPECTOR and PROFESSOR are both ranked above DESIGNER yet outside the workshop set; cut to PROFESSOR, the highest such rank (the rule itself is unit-tested in test_sanction_order_designer_eligibility.py)
- `test_sanction_orders.py::test_no_order_names_any_spelling_of_the_master_admins_mailbox`, 1 to 1: exhaustive variants: four spellings cut to three; the plain lead address is strictly weaker than the dotless and +tag/googlemail spellings, which still run with the co-designer arm
- `test_sanction_orders.py::test_three_spellings_of_one_number_are_one_order`, 3 to 1: exhaustive variants: one regex strips every non-alphanumeric; separators -, space, . cut to -
- `test_sanction_orders_xlsx.py::test_an_amount_with_no_single_figure_in_it_is_refused_and_not_guessed`, 3 to 2: exhaustive variants: "forty five thousand" is the same no-figure branch as "abc"; kept that and the two-figure range
- `test_sanction_orders_xlsx.py::test_zero_and_negative_amounts_are_refused`, 1 to 1: loop variants: one non-positive rule; 0, "0.00", -5 cut to "0.00" (the confirm schema and the table CHECK refuse it again)
- `test_usage_metrics.py::test_the_account_trail_refuses_every_rank_below_master_admin`, 4 to 1: exhaustive variants: the trail is master-admin only; DESIGNER, PROFESSOR, INSPECTOR, ADMIN cut to ADMIN, the highest tier refused
- `test_xlsx_table_value_rows.py::test_a_ref_error_over_a_formula_still_reports_the_formula`, 3 to 1: exhaustive variants: #REF!, #NULL!, #DIV/0! all hit the one starts-with-# ends-with-! rule in cell_text; cut to #REF!

Helpers removed with their last user:

- `test_ministry_dashboard_attention_export.py`: `world`: dead fixture work: the summary and four filtered listing GETs fed tests the first pass deleted; nothing asserts them (the seeded workshops stay, they make the overdue filter count meaningful)
- `test_sanction_orders.py`: `world`: dead fixture work: six bodies (stage_copy, missing_list, sanctioned, pending_queue, alias_dotted, alias_canonical) were still posted as full sanction-order creates and read back, and pending_count read twice, for tests the first pass deleted; nothing asserts them; prisma Json and json imports went with them
- `test_sanction_planned_workshop.py`: `world`: dead fixture work: three plan-row lookups (and the promoted plan row plus its workshop seeded only for one of them), a plain sanction-order create, the annual-plan listing, the workshop and stage-1 read-back, and an idle TestClient held open around the yield fed tests the first pass deleted; nothing asserts them

Kept although slow:

- `test_importers_off_the_loop.py`: the three functions are the failing_first wp3-importers-off-the-loop proofs (revert routes/annual_plan.py and routes/sanction_orders.py); no DB, the 6.6 s is the first import of the app route modules in that shard, not the tests
- `test_notify_delivery_db.py::test_approve_and_hand_on_emails_the_office_an_expiring_link`: the one happy path of approve-and-hand-on: office address validation, sealed tokenless mail, link lookup and download, resend revokes the old link (KEEP 1, 2, 5); the seconds are two app start-ups and the outbox pass
- `test_notify_delivery_review_db.py::test_approve_and_hand_on_is_one_transaction_and_survives_a_failed_delivery`: the failure path of the same journey: a lost race rolls back approval, export row and stored file, and a failed delivery still submits and can be resent (KEEP 2)
- `test_weekly_digest_db.py::test_summaries_older_than_26_weeks_are_purged`: the only test of the 26-week retention delete (removes rows, and must keep the 25-week one); it runs a forced pass over every eligible user in the shard database, which is where the file's seconds go
- `test_xlsx_dimension_bounds.py::test_an_archive_that_inflates_past_the_ceiling_is_refused_before_parsing`: zip-bomb refusal on upload (KEEP 1); the seconds are the 210 MB padding entry it must write to cross the ceiling

### Record writes, provenance, references and rich text

Deleted tests:

`test_controlled_vocabularies.py`

- `test_a_tool_row_written_before_the_enum_existed_still_saves_and_still_prints`: same rule before the database in test_an_existing_free_text_answer_survives_the_new_enum_beside_it[tool] (validate_entry accepts the stored sentence, format_value prints it); the enum refusal at the route stays in test_the_same_sentence_offered_to_the_enum_is_refused_without_taking_the_row_with_it

`test_entry_provenance.py`

- `test_a_handset_that_has_never_read_the_stage_cannot_erase_its_provenance`: same scenario as test_editing_a_hydrated_field_moves_its_provenance_to_the_editor: stored row re-sent with one hydrated field changed by a second designer; only that field moves, untouched fields keep their author

`test_entry_provenance_readers.py`

- `test_the_inspector_read_says_on_the_wire_that_it_is_read_only`: same flag on the real route in test_dw_inspector_scope.py::test_an_assigned_inspector_opens_the_workshop_and_is_told_it_is_read_only
- `test_the_dataset_archive_attributes_no_stage_field_to_anybody`: source-text read of app/api/routes/export.py
- `test_the_search_bucket_reads_no_stage_ROW_and_so_can_name_nobody`: source-text read (tokenized source) of app/api/routes/search.py

`test_ledger_atomicity.py`

- `test_a_failed_row_update_takes_its_audit_row_down_with_it`: same transaction as test_a_failure_in_the_step_write_rolls_back_the_row_and_the_ledger_together, which fails later in it (after the row update and the audit row) and asserts row, steps and ledger all rolled back
- `test_a_failed_answer_write_rolls_back_the_row_and_the_ledger_together`: same step of the same interview transaction as test_a_refused_answer_takes_the_interviews_own_edit_back_with_it (upsert_responses fails after the row update; refusal and write error both unwind the tx)

`test_measurement_provenance.py`

- `test_a_confidence_off_the_scale_is_dropped_and_never_clamped`: same helper (self_reported_confidence) reached through the public schema path in test_a_confidence_the_scale_does_not_have_is_refused_but_an_absent_one_is_not (7, -0.5) and provenance_of_marker in test_a_client_cannot_store_a_confidence_the_scale_does_not_have
- `test_a_boolean_confidence_is_not_a_confidence_of_one`: True covered through the schema in test_a_confidence_the_scale_does_not_have_is_refused_but_an_absent_one_is_not and through provenance_of_marker in test_a_client_cannot_store_a_confidence_the_scale_does_not_have
- `test_nan_and_infinity_are_not_confidences`: nan and inf covered through the schema in test_a_confidence_the_scale_does_not_have_is_refused_but_an_absent_one_is_not
- `test_a_provenance_cannot_be_edited_after_the_fact`: library behaviour: frozen dataclass raises FrozenInstanceError
- `test_an_empty_upload_is_refused_before_a_provider_is_called`: input-validation variant of the same refuse-before-provider rule kept in test_an_oversized_image_is_refused_and_the_limit_is_named; FR never had it
- `test_something_that_is_not_an_image_is_refused`: input-validation variant of the same refuse-before-provider rule kept in test_an_oversized_image_is_refused_and_the_limit_is_named; FR never had it
- `test_a_dimension_nobody_can_measure_is_refused_before_the_provider`: input-validation variant of the same refuse-before-provider rule kept in test_an_oversized_image_is_refused_and_the_limit_is_named; FR never had it

`test_record_client_key_replay.py`

- `test_a_seen_key_answers_with_the_row_the_first_create_made`: same rule through the route in test_the_product_route_answers_a_replay_without_reaching_a_single_gate (and the workshop and process replay route tests)
- `test_another_accounts_key_is_a_403_and_never_their_record`: same 403 through the route in test_a_replay_of_someone_elses_key_is_refused_by_the_route_too
- `test_a_lost_race_answers_with_the_winners_row`: same rule through the route in test_a_key_that_loses_the_index_race_is_answered_not_five_hundred

`test_record_completeness.py`

- `test_the_rules_endpoint_needs_a_sign_in`: same rule for every route: test_anonymous_route_sweep.py

`test_record_filters.py`

- `test_no_route_still_puts_a_raw_filter_string_into_an_enum_column`: source-text regex scan of app/api/routes/*.py
- `test_no_route_still_hand_rolls_a_contains_filter`: source-text AST scan of app/api/routes and app/services

`test_record_patch_clearing.py`

- `test_clearing_a_populated_field_is_still_refused_for_a_non_author`: same rule as test_record_edit_access.py::test_a_contributor_clearing_a_filled_field_is_still_refused (assert_can_contribute_fields refuses a contributor's null over a filled field)

`test_record_update_precondition.py`

- `test_the_interview_route_pops_the_key_and_asks_before_the_ledger_write`: source-text read of app/api/routes/questionnaire.py; behaviour on the interview route stays in test_roster_and_version_live.py

`test_record_update_precondition_lock.py`

- `test_a_row_written_since_it_was_read_matches_nothing_and_is_refused`: same path on real Postgres in test_two_corrections_against_one_version_cannot_both_land (the second correction's update_many matches nothing after the first commits and is a 409)

`test_record_write_path.py`

- `test_the_global_clearable_set_stays_small_and_holds_no_email`: trivial constants: membership of CLEARABLE_KEYS; a global phone entry would also fail test_a_null_the_caller_did_not_declare_clearable_is_still_stripped
- `test_the_search_route_pages_five_buckets_over_a_total_order`: trivial constants: literal value of search._ORDER

`test_reference_carry.py`

- `test_the_carried_aadhaar_is_a_mask_a_key_value_and_never_a_column`: layout and copy: report_role, column widths and label words of registry fields; mask idempotence stays in test_a_full_aadhaar_typed_into_the_carried_box_is_stored_as_the_mask (a typed mask is stored as the mask)
- `test_the_photograph_lookup_carries_nothing_a_media_entitlement_would_gate`: dataclass shape: field-name set of ReferencePhoto

`test_reference_resolver.py`

- `test_the_designer_s_own_correction_is_not_reverted`: same rule before the database in test_reference_carry.py::test_the_designers_own_answers_survive_the_widening (typed answers kept over the record, blanks still filled); the route save to hydrate path stays in the re-pointing and copy-survives DB tests

`test_rich_text_stored_columns.py`

- `TestPlainStaysPlain::test_a_truncated_document_is_read_as_prose_rather_than_blanked`: same rule as the shared vector row 'broken JSON is left alone' read by test_rich_text.py::test_a_stored_value_reads_as_the_plain_text_both_clients_show
- `TestFormattedFlattens::test_stored_document_reads_back_as_prose`: same rule as the shared vector rows read by test_rich_text.py::test_a_stored_value_reads_as_the_plain_text_both_clients_show (stored JSON with marks and lists flattens to prose); the writer half stays in TestStoredShape

Cases cut:

- `test_controlled_vocabularies.py::test_an_existing_free_text_answer_survives_the_new_enum_beside_it`, 3 to 2: exhaustive variants: two tool sentences take one path; kept the tool sentence the DB refusal test also uses, and surveyPlace
- `test_measurement_provenance.py::test_a_method_this_server_does_not_know_is_refused_and_a_lower_case_typed_is_not_typed`, 1 to 1: loop variants: PHOTO and GUESS take one unknown-value branch; GUESS dropped
- `test_measurement_provenance.py::test_only_an_account_that_could_own_the_number_may_spend_a_grid_read`, 2 to 1: exhaustive variants: one rank check; kept FIELD_CONTRIBUTOR, the highest refused role (RESEARCHER allowed is test_the_reader_writes_nothing)
- `test_record_completeness.py::test_the_filter_selects_exactly_the_rows_the_meter_flags`, 15 to 3: exhaustive variants: computed KINDS x MODES matrix cut to a literal list hitting every mode, the one kind with required rules (artisan) and every check type (product: present, anyPresent, notIn, count); every kind x mode still runs on real Postgres through its own list route in test_postgres_agrees_with_the_meter_for_every_mode
- `test_record_edit_routes_db.py::test_view_access_on_a_client_key_interview_removes_nothing`, 2 to 1: exhaustive variants: the VIEW refusal is raised by the record edit guard before any v2-specific path, so v2 on and off take one branch; kept v2 on (the default)
- `test_record_filters.py::test_an_unknown_status_is_a_422_that_names_the_values_rather_than_a_500`, 1 to 1: loop variants: enum_filter_or_422 has one not-in-allowed branch; kept a lower-case real status and the empty string
- `test_record_number_bounds.py::test_product_refuses_a_negative_on_create_and_names_the_column`, 5 to 2: exhaustive variants: five Decimal columns share one ge=0 refusal; kept a dimension (lengthInches) and a money column (sellingPrice)
- `test_record_number_bounds.py::test_product_refuses_a_negative_on_update_too`, 5 to 2: exhaustive variants: five Decimal columns share one ge=0 refusal; kept a dimension (lengthInches) and a money column (sellingPrice)
- `test_record_patch_clearing.py::test_an_entry_patch_clears_the_respondent_it_was_asked_to_retract`, 2 to 1: exhaustive variants: respondentName and notes take one exclude_unset write path; kept respondentName
- `test_record_patch_clearing.py::test_an_explicit_null_on_a_record_patch_actually_clears_the_column`, 47 to 5: exhaustive variants: computed route x every _CLEARABLE_COLUMNS entry (iterating the list cannot catch a column dropped from it) cut to one literal column per route, which still proves each route passes clearable through; ids kept in the name.column form
- `test_reference_carry.py::test_stage_one_refuses_a_craft_that_is_not_on_the_list`, 3 to 2: exhaustive variants: LEGACY and MERGED are both off-list statuses on one refusal branch; kept legacy and unknown id

Helpers removed with their last user:

- `test_entry_provenance_readers.py`: `inspection fixture, INSPECTOR, _PROSE_TOKENS, _module_code, _module_source, _blanked_code`: lost their last user
- `test_measurement_provenance.py`: `gemini fixture, _Response, ai import`: dead fixture (baseline static_check finding); no test used it
- `test_record_client_key_replay.py`: `records_service import`: lost its last user
- `test_record_completeness.py`: `itertools, httpx, FastAPI imports`: lost their last user
- `test_record_patch_clearing.py`: `_record_cases`: lost its last user
- `test_record_write_path.py`: `CLEARABLE_KEYS import`: lost its last user
- `test_reference_carry.py`: `_SHAPE_WORDS, re and mask_identity_number imports`: lost their last user
- `test_rich_text_stored_columns.py`: `FORMATTED_PLAIN, plain_from_stored import`: lost their last user

Kept although slow:

- `test_record_update_precondition_lock.py::test_two_corrections_against_one_version_cannot_both_land`: 1.5 s sleep holds the row lock; the only real-Postgres proof that two corrections against one version cannot both land

### Platform: idempotency, rate limits, proxies, request contract, releases and tool links

Deleted files:

- `test_env_file.py`: trivial config helper outside every KEEP group: .env precedence for AI keys; a wrong key fails loudly, no data or security at stake (2 cases)

Deleted tests:

`test_app_release_version_code.py`

- `test_a_release_without_a_size_is_refused`: framework behaviour: Pydantic refusing a missing required field
- `test_a_digest_that_is_sent_must_be_64_lowercase_hex_characters`: framework behaviour: Pydantic applying the declared Field pattern

`test_artisan_form_contract.py`

- `test_both_schemas_take_the_key_bounded_and_optional`: framework behaviour: Pydantic bounds on formContract; both schemas taking the key is exercised by the create and edit route tests in this file
- `test_a_review_edit_cannot_carry_the_key`: trivial constant: asserts membership of a literal set

`test_blank_names_derived_api.py`

- `test_no_name_and_no_link_is_a_readable_422`: same refusal as test_request_validation_errors.py::test_a_tool_with_neither_names_nor_links_names_every_missing_choice without a database; the real app's 422 handler is still driven by test_a_blank_toolkit_name_is_a_labelled_422_that_logs_the_path_and_not_the_value

`test_idempotency_key.py`

- `test_a_narrow_scope_token_is_never_answered_from_the_store`: same rule as test_idempotency_revoked_replay.py::test_a_scoped_token_is_never_an_idempotency_caller, which both portals hold

`test_location_stated_address.py`

- `test_a_state_without_a_district_is_not_half_an_answer`: same refusal as test_android_location_compat.py::test_a_location_with_no_district_in_either_place_is_still_refused (state, no district), which also checks the message through the real create models

`test_rate_limit.py`

- `test_rotating_the_bearer_token_does_not_buy_a_fresh_sign_in_allowance`: junk bearers never key a bucket: same rule as test_rate_limit_identity_trust.py::test_rotating_an_unverified_bearer_string_does_not_buy_fresh_buckets

`test_rate_limit_identity_trust.py`

- `test_a_viewer_supplied_forwarded_prefix_does_not_change_the_identity`: counting from the right behind our proxies is held by test_forwarded_client_trust.py::test_behind_our_proxies_the_client_is_counted_from_the_right and ::test_the_cloudfront_hop_is_believed_only_with_the_origin_secret
- `test_a_viewer_cannot_spend_another_address_bucket`: same leftmost-entry-ignored rule as test_forwarded_client_trust.py::test_behind_our_proxies_the_client_is_counted_from_the_right

`test_request_validation_errors.py`

- `test_a_blank_optional_string_becomes_none`: same blank-to-null rule as test_a_blank_remark_on_patch_is_an_explicit_clear on the real ToolUpdate
- `test_extra_keys_are_still_forbidden`: extra keys refused is asserted by test_the_handler_answers_with_the_human_shape_and_logs_paths_not_values (body.bogus extra_forbidden) and on the real ToolCreate by test_blank_names_derived_api.py
- `test_the_0_0_2_android_tool_body_validates_with_blank_names`: same 0.0.2 Android body as test_blank_names_derived_api.py::test_the_android_0_0_2_tool_body_with_blank_names_saves_and_derives_them, which posts it to the route and gets a 201
- `test_a_malformed_json_body_is_one_readable_sentence`: copy/wording: asserts the sentence; the handler's shape and privacy are held by test_the_handler_answers_with_the_human_shape_and_logs_paths_not_values

`test_tool_link_lists.py`

- `test_a_craft_id_the_caller_cannot_see_is_a_404_before_any_write`: same unknown-craft refusal as test_the_404_leaves_no_row_and_no_link_behind, which proves nothing is written; that test accepts any HTTPException, so the craft 404 status is no longer asserted (the artisan 404 still is)
- `test_an_artisan_id_the_caller_cannot_see_is_a_404_before_any_write`: same _resolve_artisan_links 404 as test_an_id_that_names_no_visible_artisan_is_a_404_even_when_it_is_already_linked, at its edge
- `test_a_non_owner_may_only_link_artisans_they_created`: same foreign-artisan 403 branch as test_adding_somebody_elses_artisan_is_still_refused, which tests it at the edge (one link already held)
- `test_a_selection_whose_joined_name_crosses_the_bound_is_refused_before_any_write`: same over-long join branch as test_the_patch_is_refused_above_the_transaction_so_nothing_is_replaced (422 at bound+1) and test_the_over_long_selection_leaves_no_row_and_no_link_behind (no writes)
- `test_an_empty_list_from_a_non_owner_is_refused_and_deletes_nothing`: refused wipe is held by test_the_refused_wipe_leaves_the_link_rows_where_they_were (nothing deleted) and test_the_second_door_on_the_craft_half_is_shut_too (403 on the craft half)
- `test_the_migration_is_additive_and_touches_no_existing_table`: source-text read of an applied 2026-09-15 migration
- `test_the_migration_is_re_runnable_and_never_concurrent`: source-text read of an applied 2026-09-15 migration

Cases cut:

- `test_android_location_compat.py::test_a_location_with_no_district_in_either_place_is_still_refused`, 1 to 1: exhaustive variants: same CREATE_MODELS loop cut from 5 models to 2
- `test_android_location_compat.py::test_a_phone_that_sends_district_only_in_metadata_can_still_create_records`, 1 to 1: exhaustive variants: loop over 5 create models (all wire the one require_location) cut to ArtisanCreate and QuestionnaireInterviewCreate
- `test_app_release_version_code.py::test_a_release_without_a_digest_is_stored_with_the_one_computed_from_the_object`, 2 to 1: exhaustive variants: absent and blank digest both reach the same `payload.sha256 or` branch; blank kept
- `test_app_release_version_code.py::test_the_version_code_is_stored_as_sent`, 3 to 1: exhaustive variants: each case gets a fresh fake store and the route copies the field with no branch; one case kept
- `test_rate_limit.py::test_wrong_passwords_close_the_door_after_the_budget_is_spent`, 2 to 1: exhaustive variants: /api/datasets/token as a credential door is held by test_the_two_doors_share_one_budget; login kept
- `test_request_validation_errors.py::test_a_blank_required_string_still_fails_as_empty`, 3 to 1: exhaustive variants: three whitespace spellings of one strip branch; whitespace-only kept
- `test_s3_object_exists.py::test_object_exists_separates_missing_from_unknown`, 3 to 2: exhaustive variants: the found case has no branch; 404 missing and 403 unknown kept
- `test_tool_link_lists.py::test_an_explicit_null_is_refused_rather_than_read_as_absent`, 4 to 2: exhaustive variants: create x update x two keys cut to the update (where a null would wipe links) for both keys
- `test_web_proxy_viewer_address.py::test_a_forged_or_malformed_address_is_never_believed`, 7 to 3: exhaustive variants: 7 cases over 3 branches of trusted_viewer_address; kept secret header missing, secret short by one character, right secret with a list for an address

Helpers removed with their last user:

- `test_response_compression.py`: `client`: five fixture routes (/docx /tiny /preencoded /nocontent /varied) and the gzip import lost their last test in the first pass
- `test_tool_link_lists.py`: `_drive_create, BACKEND, MIGRATION, _sql`: lost their last users with the tests above; pathlib import removed

Kept although slow:

- `test_forwarded_client_trust.py`: 5.8 s DR / 2.8 s FR in the int tsv is the failing-first job relaunching pytest twice for the 6 proofs; the file runs in 0.01 s; the 6 failing_first functions and the counted-from-the-right happy path stay

### AI features, dictation, transcript insights and media access

Deleted files:

- `test_media_cdn_permissions.py`: same rule as test_media_presigned_reads.py::test_a_withheld_node_is_never_signed: the media_withheld branch strips the node before any signer (CDN or S3) runs, and that test asserts every takeable key is gone and no signer was called (1 cases)

Deleted tests:

`test_ai_layer_history.py`

- `test_an_id_that_is_not_this_workshops_is_a_404`: trivial: a made-up id is a 404; the outsider test covers the real cross-workshop refusal

`test_ai_layers.py`

- `test_the_migration_enforces_the_source_pair_in_the_database`: source-text read of an applied migration .sql
- `test_deletion_is_soft_so_a_declined_suggestion_stays_on_record`: same rule as test_no_update_this_module_can_produce_touches_content_or_provenance (deletion is an UPDATE of deletedAt)

`test_ai_provider_replies.py`

- `test_a_text_verb_moves_to_the_fallback_gemini_model_on_404`: pins model-name constants; provider fallback is not a KEEP group (no data, security or critical journey)

`test_ai_verbs.py`

- `test_no_verb_can_write_into_stage_data`: covered by test_every_verb_produces_an_insert_and_never_an_edit (table is DwAiLayer)
- `test_an_impossible_rung_is_refused_before_the_words_are_sent_anywhere`: source-text read (inspect.getsource ordering in route handlers); placement half is a chain-shape rule with no data loss
- `test_the_migration_adds_every_new_value_and_column`: source-text read of an applied migration .sql
- `test_a_malformed_verb_body_is_refused_before_the_gate_is_even_reached`: framework behaviour: FastAPI/Pydantic refuses a body missing a required field before the handler
- `test_every_language_a_client_can_send_goes_through_the_guard`: source-text read (inspect.getsource for clean_language calls)
- `test_every_verb_counts_a_refused_run_and_not_only_a_successful_one`: source-text read (inspect.getsource for _count_refused_run)

`test_dictation_consent_and_cap.py`

- `test_only_a_refusal_stops_the_gate`: internal helper exercised through the route: no-answer, consented and revoked dictation tests cover all three states
- `test_a_consent_that_names_no_workshop_is_refused`: trivial: the route always passes the path's workshop id
- `test_a_consent_can_never_be_written_into_a_stage_entry`: internal invariant no public path reaches; test_the_workshop_write_touches_only_the_three_consent_columns covers what is written
- `test_the_decision_log_actor_outlives_the_account`: source-text read: restates onDelete clauses of schema.prisma and an applied migration
- `test_the_migration_is_additive_and_says_how_to_roll_back`: source-text read of an applied migration .sql
- `test_the_id_less_route_transcribes_nothing_and_charges_nothing`: dead feature: the retired id-less route only answers 410

`test_market_analysis.py`

- `test_analyse_joins_every_part_and_reports_the_sample_it_used`: pure computation outside every KEEP group; asserts only counts and that a verdict is one of four

`test_market_research_providers.py`

- `test_an_enormous_catalogue_is_refused_before_a_byte_is_read`: server-configured local file, no user input: not a KEEP group

`test_media_derivation.py`

- `test_completion_resolves_the_original_before_it_writes_anything`: source-text read (inspect.getsource ordering in complete_media_upload)

`test_media_entitlement.py`

- `test_a_caller_supplied_media_url_is_ignored`: same assertions inside test_a_whole_shipped_client_body_still_succeeds_and_the_server_values_win (hostile url never stored)
- `test_a_caller_supplied_transcript_is_ignored`: same assertions inside test_a_whole_shipped_client_body_still_succeeds_and_the_server_values_win (planted transcript never stored)
- `test_the_dataset_download_boolean_does_not_hand_over_every_transcript`: same rule as test_the_dataset_download_boolean_does_not_hand_over_every_url: one media_withheld branch strips url and transcript together
- `test_a_file_tagged_to_a_workshop_this_account_is_not_on_is_still_withheld`: same rule at the route: test_a_photograph_of_a_workshop_this_account_is_not_on_is_refused

`test_media_presigned_reads.py`

- `test_an_html_typed_row_is_signed_as_an_inert_attachment`: same media_mime.signed_read_headers branch (not uploadable -> octet-stream attachment) as test_a_row_with_no_stored_type_signs_as_an_attachment
- `test_an_svg_is_signed_as_an_inert_attachment`: same rule as test_media_storage_private.py::test_xml_document_types_are_never_served_inline[image/svg+xml]

`test_media_record_access_reads.py`

- `test_media_url_owners_names_only_the_scoped_files`: internal helper exercised through the route: test_media_record_access_gates.py::test_a_subset_grant_does_not_release_the_owners_other_media (media_url_scope calls media_url_owners)

`test_media_retry_guard.py`

- `test_a_job_in_any_other_state_is_refused_with_409`: each refused state already gets its 409 asserted by test_a_processing_job_keeps_its_lock, test_a_completed_job_is_not_re_sent_to_the_provider and test_a_refused_retry_writes_nothing_at_all

`test_model_artifact_download.py`

- `test_a_resume_answers_206_from_exactly_that_offset`: same Starlette FileResponse range path as test_asr_model_download.py::test_a_resume_from_the_middle_answers_206_at_exactly_that_offset

`test_presign_validation.py`

- `test_svg_is_refused_because_it_is_a_script_capable_xml_document`: same is_uploadable_mime rule as test_media_storage_private.py::test_xml_document_types_cannot_be_uploaded[image/svg+xml]
- `test_complete_runs_the_same_deny_list_as_the_presign_door`: same rule as test_complete_refuses_a_type_that_was_swapped_after_the_presign (complete runs _assert_uploadable)

`test_stt_providers.py`

- `test_elevenlabs_falls_back_to_scribe_v2_when_scribe_v3_refuses_the_request`: model-name fallback inside one provider: pins model ids, not a KEEP group (same call as the Gemini fallback in test_ai_provider_replies.py)
- `test_a_second_refusal_is_a_real_failure`: the other half of the same in-provider model fallback

`test_subtitles.py`

- `test_a_cue_that_ends_before_it_starts_is_refused`: same Cue rule through the public verb: test_ai_verbs.py::test_a_malformed_fragment_refuses_the_run_rather_than_producing_an_unopenable_file (subtitle() wraps SubtitleError)

`test_transcription_service_portal.py`

- `test_a_missing_settings_row_reads_as_paused_and_a_row_can_unpause`: trivial getter; the missing-row-means-paused rule is exercised by test_transcribe_now_refuses_while_paused_and_sends_nothing (settings row None)

Cases cut:

- `test_ai_layers.py::test_a_layer_with_no_named_model_is_refused`, 3 to 2: exhaustive variants: blank values cut to whitespace-only and None
- `test_ai_layers.py::test_only_the_designer_set_may_write_a_layer`, 8 to 3: exhaustive variants: 4 routes x 2 refused roles cut to PROFESSOR (highest refused: outranks DESIGNER, outside DESIGN_WORKSHOP_ROLES) on create, accept and delete
- `test_ai_layers.py::test_the_layer_list_is_gated_by_the_workshop_and_not_by_the_role`, 2 to 1: exhaustive variants: DESIGNER reaching is the trivial side; RESEARCHER reaching is the rule
- `test_ai_layers_on_device.py::test_only_the_designer_set_may_record_a_device_layer`, 2 to 1: exhaustive variants: refused roles cut to PROFESSOR, the highest tier outside DESIGN_WORKSHOP_ROLES
- `test_ai_provider_replies.py::test_version_cost_and_badges_follow_one_admin_rule`, 4 to 2: exhaustive variants: cut to MINISTRY_ADMIN (lowest content admin) sees, DESIGNER does not
- `test_ai_verbs.py::test_a_designer_meets_the_workshop_check_before_anything_is_sent_anywhere`, 5 to 3: exhaustive variants: shares the cut VERB_CALLS list (proofread, translate, caption)
- `test_ai_verbs.py::test_a_language_field_cannot_carry_an_instruction`, 4 to 2: exhaustive variants: attacks cut to a short punctuated instruction (character rule) and a 60-char value (40-char cap)
- `test_ai_verbs.py::test_every_verb_produces_an_insert_and_never_an_edit`, 5 to 2: exhaustive variants: every verb cut to proofread (text) and subtitle (timed)
- `test_ai_verbs.py::test_only_the_designer_set_may_run_a_verb`, 10 to 3: exhaustive variants: 5 verb routes x 2 refused roles cut to PROFESSOR (highest refused tier) on proofread, translate, caption
- `test_asr_model_download.py::test_a_file_name_the_artifact_does_not_have_is_a_404_and_never_a_path`, 4 to 2: exhaustive variants: names cut to the encoded traversal and the .bak prefix match
- `test_asr_model_download.py::test_an_account_that_cannot_run_a_workshop_is_refused_the_model`, 5 to 1: exhaustive variants: computed every-role-outside-workshops matrix cut to PROFESSOR (highest refused)
- `test_dictation_consent_and_cap.py::test_a_workshop_with_no_answer_dictates_because_consent_is_assumed_by_default`, 3 to 2: exhaustive variants: lowercase 'granted' dropped (GRANTED is test_a_consented_workshop_reaches_the_provider_and_gets_its_words_back); keeps NOT_RECORDED and null
- `test_dictation_consent_and_cap.py::test_every_upload_that_reached_a_provider_is_counted`, 4 to 2: exhaustive variants: COMPLETED is the consented happy-path test; keeps FAILED and RATE_LIMITED, next to the UNAVAILABLE refund edge in test_dictation_cap_race.py
- `test_dictation_consent_and_cap.py::test_only_the_designer_set_may_record_a_consent_or_spend_a_dictation`, 6 to 3: exhaustive variants: 3 routes x 2 refused roles cut to PROFESSOR (highest refused tier)
- `test_failed_job_supersede_db.py::test_a_new_job_reuses_the_newest_failure_and_completing_it_leaves_no_failure`, 5 to 1: exhaustive variants: open_job has no per-type branch; 5 job types cut to MEASUREMENT (TRANSCRIPTION is the reuse test); each case seeds a user and media row
- `test_media_derivation.py::test_a_provenance_that_does_not_say_how_the_copy_was_made_is_refused`, 3 to 2: exhaustive variants: missing-field-with-stray-key case dropped; keeps unknown method and NaN measurement
- `test_media_entitlement.py::test_a_media_node_without_a_matching_tag_pair_fails_closed`, 5 to 2: exhaustive variants: neither-column is test_the_same_uploaders_untagged_file_is_still_withheld; keeps id-without-type and a different record type
- `test_media_file_missing.py::test_a_head_that_storage_refuses_or_cannot_find_reads_as_a_missing_file`, 3 to 2: exhaustive variants: 404 dropped; keeps the present object and S3's 403-for-missing edge
- `test_media_orphan_recovery.py::test_a_process_or_step_can_be_relinked`, 2 to 1: exhaustive variants: one relink target type (processstep) is enough for the admin repair path
- `test_media_processing_jobs.py::env`, 5 to 1: the seed loop made a job per panel status but the test reads only the FAILED one; four DB inserts cut
- `test_media_storage_private.py::test_presign_parts_refuses_unbounded_or_invalid_part_lists`, 4 to 2: exhaustive variants: keeps the 20,000-part list and part 10,001 (the S3 bound)
- `test_media_storage_private.py::test_v2_presign_refuses_a_browser_executable_content_type`, 4 to 1: exhaustive variants: the type rule is the shared media_mime check tested above; one SVG case proves the v2 door uses it
- `test_media_storage_private.py::test_xml_document_types_are_never_served_inline`, 11 to 3: exhaustive variants: shares the cut XML_TYPES list
- `test_media_storage_private.py::test_xml_document_types_cannot_be_uploaded`, 11 to 3: exhaustive variants: XML_TYPES cut to image/svg+xml, a vendor +xml and upper-case text/xml with parameters (the matcher's edges)
- `test_model_artifact_download.py::test_a_path_outside_the_pinned_files_is_never_served`, 3 to 2: exhaustive variants: second traversal form dropped; keeps file-name traversal and an unpinned file in the directory
- `test_model_artifact_download.py::test_an_account_outside_workshops_sees_image_models_and_not_speech`, 5 to 1: exhaustive variants: computed every-role-outside-workshops matrix cut to PROFESSOR
- `test_model_artifact_download.py::test_bytes_that_do_not_match_the_pin_are_refused_before_the_body`, 3 to 1: exhaustive variants: tamper kinds cut to same-size WRONG_DIGEST (a short or missing file also fails the digest); asr file keeps WRONG_SIZE
- `test_one_consent_store_sends.py::test_the_insights_and_drafting_sends_ask_the_same_rule`, 1 to 1: loop variants: transcription_verdict uses the send kind only for the refusal wording; three kinds cut to INSIGHTS
- `test_presign_validation.py::test_a_type_a_browser_executes_is_refused`, 7 to 3: exhaustive variants: keeps upper-case HTML, HTML with parameters and JavaScript (xhtml is an +xml type tested in test_media_storage_private.py)
- `test_presign_validation.py::test_a_type_the_fleet_sends_is_accepted`, 3 to 2: exhaustive variants: one image/* family rule; keeps image/jpeg and image/heic
- `test_presign_validation.py::test_anything_outside_the_families_is_refused`, 4 to 2: exhaustive variants: keeps empty and a real unknown type
- `test_provision_model_artifacts.py::test_fetched_bytes_that_do_not_match_the_pin_are_refused_and_never_go_live`, 2 to 1: exhaustive variants: same-size WRONG_DIGEST kept (a short file also fails the digest); test_a_refused_file_stops_the_run_before_the_next_one already uses a short file
- `test_transcript_insights.py::test_a_refused_key_or_request_spends_once_and_closes_the_job`, 3 to 2: exhaustive variants: one case per refusal sentence (key, request); the too-large fault maps to the same REQUEST_REFUSED
- `test_transcript_insights.py::test_a_retried_failure_spends_nothing`, 3 to 2: exhaustive variants: retryable faults cut to busy and a provider problem

Helpers removed with their last user:

- `test_ai_provider_replies.py`: `_Response`: lost its last user
- `test_asr_model_download.py`: `_MAY_NOT_DOWNLOAD`: lost its last user
- `test_dictation_consent_and_cap.py`: `MIGRATION`: lost its last user
- `test_market_analysis.py`: `_survey`: lost its last user
- `test_market_research_providers.py`: `_catalogue_settings`: lost its last user
- `test_media_entitlement.py`: `_complete_audio_with_transcript`: lost its last user
- `test_media_entitlement.py`: `_tagged_media`: lost its last user
- `test_media_entitlement.py`: `env`: team_photo and plain_photo seeds (and their URL constants) had no reader left
- `test_media_record_access_gates.py`: `env`: open_workshop, its DENIED assignment and the removed photo were seeded but read by no test
- `test_media_retry_guard.py`: `REFUSED`: lost its last user; JOB_KEYS also loses the three refuse/* seeds and three requeue/runafter seeds no test read

Kept although slow:

- `test_failed_job_supersede_db.py::test_the_cleanup_script_removes_only_superseded_failures_and_is_idempotent`: KEEP 2: the cleanup script deletes only superseded failures and keeps spend rows
- `test_media_processing_jobs.py::test_the_filter_narrows_within_the_caller_scope_and_never_widens_it`: KEEP 1: the job filter never widens the caller's scope (module seed, 0.87 s)
- `test_paid_ai_allowance_db.py::test_the_counters_live_in_the_database_and_survive_a_restart`: failing_first proof and money: paid AI counters live in the database and survive a restart

### Data explorer, data report routes, datasets, search and exports

Deleted tests:

`test_data_explorer_db.py`

- `test_a_folder_listing_and_its_zip_walk_cost_the_same_statements_at_any_size`: query-count check (performance), banned kind
- `test_a_folder_transcript_zip_costs_the_same_statements_at_any_size`: query-count check (performance), banned kind; zip contents covered by test_data_explorer_units.py::test_folder_transcript_zip_writes_each_format_and_skips_unreadable_ones
- `test_a_large_folder_manifest_stays_within_a_memory_bound`: memory bound (performance), banned kind; a whole streamed manifest is covered by test_manifest_stream.py::test_a_manifest_larger_than_one_chunk_is_whole
- `test_browse_by_type_pages_and_searches_every_row`: same rule at the DB layer as test_data_explorer_units.py::test_browse_pages_flag_a_cut_list_and_search_every_row (envelope, removedAt, every word)
- `test_table_search_finds_a_row_past_the_preview_and_a_sheet_downloads_as_csv`: same rules as test_data_explorer_units.py::test_table_search_matches_every_word_across_all_rows_not_the_preview and ::test_a_sheet_downloads_as_csv_with_a_bom_in_bounded_chunks; paging in test_data_report_paging.py

`test_data_explorer_memory.py`

- `test_the_reducer_keeps_the_loudest_sample_of_every_block_across_chunk_edges`: waveform display internals, not a kept kind; waveform source safety is in test_data_explorer_units.py
- `test_bucket_always_gives_the_asked_number_of_values_between_zero_and_one`: trivial waveform math, display only
- `test_decode_reads_a_real_recording`: ffmpeg (library) behaviour for a display waveform
- `test_decode_refuses_what_is_not_sound`: ffmpeg (library) behaviour for a display waveform
- `test_a_busy_decoder_says_so`: waveform decoder slot, display only
- `test_no_ffmpeg_is_a_decode_failure`: trivial branch of the display waveform
- `test_only_workshop_folders_have_an_overview`: internal path helper; trivial 404 branch
- `test_artisan_of_reads_both_artisan_folder_shapes`: internal path helper
- `test_coverage_marks_each_section_complete_partial_or_missing`: covered by test_data_overview.py::test_the_overview_counts_every_artisan_and_section (complete, partial, missing)
- `test_transcript_and_review_counts`: covered by test_data_overview.py::test_the_overview_counts_every_artisan_and_section (transcript and review totals)
- `test_view_state_is_checked_and_normalised`: exhaustive validation variants; the route refusal is test_data_explorer_memory_db.py::test_saved_views_are_private_until_shared_and_only_the_owner_changes_them (bad state 422)

`test_data_explorer_memory_db.py`

- `test_a_second_visit_counts_what_arrived_since_the_first`: new-since-last-visit badge, display only; not a kept kind
- `test_the_waveform_is_made_once_and_only_for_sound`: waveform caching (performance) of a display feature
- `test_the_workshop_overview_counts_coverage_and_costs_the_same_at_any_size`: query-count check (performance); overview numbers covered by test_data_overview.py::test_the_overview_counts_every_artisan_and_section
- `test_tree_counts_and_capture_times_cost_the_same_at_any_size`: query-count check (performance); grouped counts covered by test_data_explorer_round5.py::test_type_folders_count_with_one_grouped_query

`test_data_explorer_reach.py`

- `test_every_by_workshop_level_counts_what_its_walk_would_hold`: same rule as test_data_explorer_reach_db.py::test_every_by_workshop_folder_counts_what_its_zip_walk_holds, which runs the real SQL against the real walk
- `test_the_statement_count_does_not_depend_on_the_number_of_children`: query-count check (performance)
- `test_deleted_sittings_are_hidden_where_the_portal_hides_them`: folder count display of a soft-deleted sitting; the sitting itself is hidden by the listing
- `test_by_workshop_counts_are_wired_into_the_tree`: wiring covered by test_data_explorer_reach_db.py::test_every_by_workshop_folder_counts_what_its_zip_walk_holds through GET /data/tree

`test_data_explorer_reach_db.py`

- `test_a_craft_listing_costs_the_same_with_two_or_eight_artisans`: query-count check (performance)

`test_data_explorer_round4.py`

- `test_search_numbers_each_match_by_its_place_in_the_whole_sheet`: row numbers covered by test_data_report_paging.py::test_a_search_pages_to_its_last_match
- `test_each_section_links_to_the_sitting_that_answered_it`: link hrefs covered by test_data_overview.py::test_the_overview_counts_every_artisan_and_section
- `test_asking_for_clear_voices_queues_one_job_or_says_no`: the gate is test_clear_voices_is_offered_only_when_switched_on_keyed_and_consented; the rest asserts a fake enqueue was called
- `test_the_isolated_copy_is_signed_inline_or_is_a_404`: mock-only: asserts the signer was called with the key
- `test_peaks_say_whether_an_isolated_copy_exists`: trivial response shape of a display endpoint

`test_data_explorer_round5.py`

- `test_uploader_levels_group_by_their_child_key`: folder count display; the grouped-count rule and its scope are kept in test_type_folders_count_with_one_grouped_query
- `test_levels_a_grouped_query_cannot_express_say_null_without_querying`: trivial null branch, 4 exhaustive levels
- `test_a_file_carries_its_capture_time_and_text_carries_none`: trivial field getter (capturedAt)
- `test_manifest_lines_carry_the_capture_time`: trivial field getter (capturedAt)

`test_data_explorer_round6.py`

- `test_a_refused_thumbnail_is_not_rendered_again_while_storage_refuses`: render-count check (performance); the 0.0.16 fallback is kept in test_a_thumbnail_that_cannot_be_stored_falls_back_to_the_original
- `test_ensure_thumbnail_still_hands_back_the_rendered_bytes_when_storage_refuses`: same fallback as test_a_thumbnail_that_cannot_be_stored_falls_back_to_the_original
- `test_a_stored_thumbnail_redirects_to_itself`: happy path of a display thumbnail; mock signer
- `test_the_refused_thumbnail_memory_is_capped_and_expires`: memory bound (performance)
- `test_one_storage_client_serves_every_call_and_thread`: client reuse (performance)
- `test_storage_calls_do_not_grow_memory`: memory bound (performance)

`test_data_explorer_sort_db.py`

- `test_browse_and_record_media_sort_in_the_database_across_pages`: display ordering; the database order clauses are test_data_explorer_sort_units.py::test_browse_orders_in_the_database_with_a_stable_tail and paging without repeats is ::test_paging_a_sorted_list_never_repeats_or_skips

`test_data_locate_design_workshops.py`

- `test_design_workshops_are_the_default_and_empty_legacy_trees_are_hidden`: display: which tree is the default; the access edge (no design workshop tree without access) is test_without_design_workshops_the_workshop_tree_stays_the_default
- `test_legacy_trees_stay_when_they_hold_workshops_but_design_workshops_lead`: display: tree order and default
- `test_the_static_taxonomy_list_is_never_mutated`: internal helper detail
- `test_visible_taxonomies_ask_whether_any_legacy_workshop_exists`: display: hiding an empty legacy tree
- `test_a_craft_in_a_legacy_workshop_keeps_its_legacy_folder`: variant of the locate path kept in test_a_craft_with_no_legacy_workshop_is_located_through_its_design_workshop
- `test_an_artisan_filed_under_a_design_workshop_is_located_there`: variant of the locate path kept in test_a_craft_with_no_legacy_workshop_is_located_through_its_design_workshop
- `test_locate_flags_a_located_record`: happy path of the same locate rule as test_a_craft_with_no_legacy_workshop_is_located_through_its_design_workshop; the route failure path stays
- `test_locatable_ids_batch_crafts_and_artisans`: batch variant of the same locate rule; the design-workshop access edge stays in test_a_craft_with_no_legacy_workshop_is_located_through_its_design_workshop
- `test_search_marks_which_crafts_and_artisans_open_in_data`: mock-only: locatable_ids is faked and the test reads back the fake
- `test_a_design_workshop_folder_names_its_record`: trivial getter
- `test_design_workshop_badges_count_what_the_header_counts`: same rule at the DB layer in test_data_explorer_dw_counts_db.py (folder counts sum to the header records)

`test_data_overview.py`

- `test_a_folder_below_the_workshop_has_no_overview`: trivial 404 branch of a dashboard

`test_data_report_options.py`

- `test_parse_reads_every_option_and_refuses_nonsense`: same refusal at the route in test_unknown_options_are_a_422_and_an_empty_pick_is_a_404; parsing is exercised by test_the_xlsx_follows_the_options_and_reuses_one_build

`test_data_report_share.py`

- `test_expiry_days_refuse_out_of_range`: same refusal at the route in test_data_report_share_db.py::test_revoked_and_expired_links_are_gone (0 and 31 days answer 422)
- `test_snapshot_carries_numbers_only`: same rule at the route in test_data_report_share_db.py::test_a_link_opens_logs_and_never_carries_transcript_text (no transcript text, kpis, charts)

`test_data_transcripts_docx.py`

- `test_a_folder_without_transcripts_is_a_404`: trivial empty branch
- `test_a_full_queue_says_when_to_come_back`: same ReportQueue refusal as test_data_report_bounds.py::test_a_full_queue_says_when_to_come_back

`test_dataset_api.py`

- `test_a_rejected_admin_cannot_mint_a_token`: same refusal at the DB layer in test_platform_access_gate.py::test_a_rejected_admin_cannot_mint_a_dataset_token (detail, 403 and X-Access-Status REJECTED); the mint gate is assert_access_admits, shared with sign-in
- `test_the_stream_walks_by_keyset_and_never_by_offset`: query shape (keyset vs offset) is performance; every row reaching the stream is test_ndjson_emits_one_complete_record_per_line_and_declares_the_total

`test_search_unified.py`

- `test_build_sql_applies_the_permission_predicate_in_every_list`: asserts the text of generated SQL; the permission predicate is driven against the real index in test_a_designer_sees_only_the_workshops_they_may_open and test_a_researcher_is_refused_design_workshop_types

Cases cut:

- `test_data_explorer_dw_counts_db.py::test_every_filter_gives_the_same_count_to_the_tree_header_tabs_and_facets`, 1 to 1: exhaustive variants: 16 filter loop cases cut to 5 at the edges of the 0.0.15 regression (media-only IMAGE, has transcript, record type media, record status APPROVED, the tables-only design workshop)
- `test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages`, 1 to 1: exhaustive variants: 11 tree sort cases cut to 3 (name asc, the default with case folding and folders first; recorded desc, the created-date fallback; duration asc, missing values last); the paging across cursor pages without repeats is the kept rule. No test orders size, type, added, modified or name descending any more: display ordering, not a kept kind
- `test_data_explorer_sort_db.py::test_transcripts_list_sorts_before_it_pages`, 1 to 1: exhaustive variants: 3 sorts cut to 2 (name desc, duration desc with missing values)
- `test_export_manifest_tree.py::test_an_artisan_no_workshop_reaches_still_gets_a_folder`, 2 to 1: exhaustive variants: with and without a workshop take the same orphan-folder branch; the with-workshop case is the one that regressed
- `test_reader_media_and_pool_directory.py::test_roles_that_cannot_hold_a_post_are_refused_the_oversight_files`, 3 to 2: exhaustive variants: inspector and designer refused stay; professor takes the same not-a-post-holder branch
- `test_reader_media_and_pool_directory.py::test_roles_that_cannot_inspect_are_refused_the_inspection_files`, 3 to 2: exhaustive variants: designer (lowest) and director (highest non-inspector) refused stay; professor is between them on the same branch
- `test_search_embedding_consent.py::test_a_withdrawn_consent_stops_the_next_embedding`, 3 to 1: exhaustive variants: the three kinds share one consent check; every kind stays covered by test_words_without_consent_are_never_sent_and_do_not_block_the_rest
- `test_search_unified.py::test_an_unknown_sort_is_422`, 1 to 1: exhaustive variants: 4 bad sorts in the loop cut to a bad direction and an unknown key

Helpers removed with their last user:

- `test_data_explorer_memory.py`: `_pcm, _q`: lost their last user
- `test_data_explorer_memory_db.py`: `_media`: lost its last user
- `test_data_explorer_round4.py`: `USER, _Jobs`: lost their last user
- `test_data_explorer_round5.py`: `RECORDED, CREATED`: lost their last user
- `test_dataset_token_budget.py`: `ACCOUNTS`: the researcher account was seeded but no test reads it

Kept although slow:

- `test_data_explorer_db.py::test_a_folder_of_more_than_five_hundred_pages_to_its_last_item`: 1.9 s (1234 rows): the only proof a folder past the old 500 cap pages to its last file (no dead-end lists); fixture size cannot be cut without rewriting it
- `test_data_explorer_dw_counts_db.py::test_every_filter_gives_the_same_count_to_the_tree_header_tabs_and_facets`: was 5.5 s; the one regression for the 0.0.15 count mismatch across tree, header, tabs and facets; now about a third of the requests
- `test_data_report_db.py`: about 1.9 s; data integrity of the report numbers against the database
- `test_dataset_token_budget.py`: about 4 s; security: the token mint budget and lockout of the dataset API, nothing else covers it

### Artisans, crafts, maps, geography and cross-portal

Deleted files:

- `test_cross_portal_shared_modules.py`: all six modules are pinned by shared/backend-common.sha256: sync_common --check holds each file to the manifest and peer_checkout.sh fails the backend job when the manifest differs from the other portal's (6 cases)
- `test_map_point_keys.py`: parse_stated_key detail of the map drill-down key: no write, permission or contract; map_points and geography differ between portals so the same decision is made in both (1 cases)

Deleted tests:

`test_address_districts.py`

- `test_dissolved_district_is_not_guessed_at`: same refusal as test_unreconcilable_geocoder_value_raises_rather_than_writing_free_text (value not on the list raises)
- `test_district_without_a_state_asks_for_the_state_first`: variant of the district refusal kept in test_district_of_the_wrong_state_is_rejected_and_names_the_right_one; asserts wording
- `test_unknown_state_reports_the_state_not_the_district`: variant of the district refusal kept in test_district_of_the_wrong_state_is_rejected_and_names_the_right_one; asserts wording

`test_artisan_card.py`

- `test_the_shared_module_is_the_same_bytes_in_both_portals`: duplicate of shared/backend-common.sha256 (artisan_card.py pinned, checked by sync_common --check); on CI the sibling path resolves to its own checkout so it compares the file with itself

`test_artisan_card_routes.py`

- `test_an_unknown_code_is_the_same_404`: an unknown code answering 404 is asserted by test_misses_are_limited_and_hits_never_count; the forged-tag 404 body stays in test_resolve_refuses_a_mistyped_code_and_a_forged_tag

`test_artisan_import.py`

- `test_the_ledger_row_is_written_before_any_artisan`: the ledger row's creation is asserted by test_the_workbook_itself_is_never_stored_only_its_filename (its keys) and its filled-in counts by test_the_import_is_recorded_in_the_ledger_with_masked_problems

`test_artisan_xlsx.py`

- `test_a_state_that_is_not_on_the_list_is_refused_rather_than_stored`: same refusal as the state case of test_a_row_that_produced_an_error_never_becomes_an_artisan
- `test_an_aadhaar_that_fails_its_checksum_is_reported_with_its_row_number`: same input and refusal as test_a_reported_aadhaar_is_masked; row numbers are asserted by test_an_unreadable_required_column_reports_the_row_and_imports_nothing_for_it; rest is wording
- `test_the_refused_rows_error_count_matches_the_rows_the_importer_will_call_refused`: same balance at a lower layer: test_artisan_import.py::test_every_report_balances_rows_read_against_what_became_of_each_row checks it on the report

`test_craft_master.py`

- `test_the_list_holds_455_crafts_in_9_categories_and_36_sub_categories`: data-file counts: craft_master_list.json is pinned by shared/backend-common.sha256 and test_craft_catalogue_api.py::test_the_catalogue_is_the_whole_list_in_order_with_an_etag checks the 455 served in serial order
- `test_error_bodies_carry_a_code_and_the_agreed_sentence`: copy/wording; the CRAFT_IN_USE/CRAFT_EXISTS/CRAFT_NOT_IN_LIST codes are asserted at the routes by test_craft_catalogue_api.py
- `test_the_shared_file_is_the_pinned_one`: in-test digest pin duplicates test_the_sibling_portal_carries_the_same_file (CI sets SIBLING_REPO to the peer checkout) and, for 5 files, shared/backend-common.sha256

`test_craft_master_migration.py`

- `test_the_committed_migration_is_what_the_generator_writes`: generated-file currency, not an outcome: test_the_migrated_database_holds_the_list checks every crafted row the migration lands, test_the_migration_keeps_every_existing_craft its additivity

`test_cross_portal_explore_peer.py`

- `test_text_narrows_the_listing_and_an_unknown_type_is_empty`: filter variant of the peer listing; signing, scope, shareable-only and secrets stay in test_a_listing_without_text_is_signed_scoped_and_shareable_only
- `test_a_craft_code_from_elsewhere_finds_nothing`: filter variant of the peer listing (craft-code filter); results stay shareable-only either way

`test_cross_portal_identity.py`

- `test_the_feature_is_off_without_the_fingerprint_key`: cross-portal duplicate: cross_portal.active is in the backend-common-pinned cross_portal.py and FR's test_active_needs_the_flag_and_both_long_secrets is the stronger copy (flag, token, key and length edges)
- `test_lookup_and_link_are_off_without_the_fingerprint_key`: same off-switch at the route: test_everything_is_404_until_the_url_and_secrets_are_set shows the route answers 404 when cross_portal.active is false; the key edge is FR's test_active_needs_the_flag_and_both_long_secrets
- `test_the_shared_module_is_the_same_bytes_in_both_portals`: duplicate of shared/backend-common.sha256 (cross_portal.py pinned); on CI the sibling path resolves to its own checkout

`test_cross_portal_search_caller.py`

- `test_the_shared_vocabulary_matches_the_contract`: constants snapshot of the backend-common-pinned cross_portal.py; the role refusal is driven by test_a_field_contributor_is_not_permitted_and_no_call_is_made and the item projection by test_cross_portal_search_peer.py::test_items_carry_only_the_projection*

`test_map_coverage.py`

- `test_planned_and_held_are_never_added_together`: count composition of the coverage fold: no write, permission or contract

`test_map_narrowing.py`

- `test_a_state_that_is_not_a_state_matches_nothing`: drill-down filter matching of a private helper (_pair_belongs): no write, permission or contract; the drill-down's permission wheres are separate

`test_map_points_folding.py`

- `test_neither_source_means_unplaced`: same no-guess rule at a lower layer: test_geography.py::test_no_state_means_unplaced_rather_than_a_guess and test_place_atlas.py::test_what_cannot_be_resolved_says_so

`test_shared_map_files.py`

- `test_the_shared_kotlin_matches_the_other_portal`: all five Kotlin files are pinned by shared/android-common.sha256 (sync_common --check plus the peer manifest compare); the unpinned blobs and texts stay

`test_standard_values.py`

- `test_every_write_route_applies_the_standard_values`: source-text test (counts _standardise calls in route source): banned kind
- `test_the_shared_files_match_their_pinned_digest`: in-repo digest pin: standard_values.json is pinned by shared/backend-common.sha256 and the vectors sit in shared/, which peer_checkout.sh compares with the peer; the sibling test the _about cites stays

`test_user_ai_keys.py`

- `test_a_database_hiccup_degrades_to_the_deployments_key`: second failure variant of the same fall-back: the undecryptable-key test keeps the key failure path and the row flag write

Cases cut:

- `test_artisan_card_routes.py::test_resolve_finds_by_qr_and_by_typed_code`, 1 to 1: loop variant cut: lower-case spaced short code dropped, input normalisation is held by the shared parse vectors in test_artisan_card.py; QR token and typed code stay
- `test_artisan_card_routes.py::test_the_id1_and_a6_pdfs`, 1 to 1: loop variant cut: A6 size dropped, the ID-1 card PDF (masking, no phone, file name) stays; FR keeps the same single ID-1 case
- `test_artisan_import.py::test_a_masked_pehchan_row_is_refused_rather_than_created_without_its_card_number`, 3 to 1: exhaustive variants: the masked-number refusal returns before the Yes/No flag is read; blank and No dropped, Yes (holder whose number would be lost) stays
- `test_artisan_xlsx.py::test_a_pehchan_mask_in_the_upload_is_refused`, 3 to 1: exhaustive variants: the masked-number branch ignores the flag; Yes stays
- `test_artisan_xlsx.py::test_a_row_that_produced_an_error_never_becomes_an_artisan`, 3 to 2: masked Pehchan case dropped: test_a_pehchan_mask_in_the_upload_is_refused asserts the same row never becomes an artisan
- `test_craft_master.py::test_the_sibling_portal_carries_the_same_file`, 14 to 9: 5 files already held by shared/backend-common.sha256 (checked against the peer by peer_checkout.sh) dropped: craft_master_list.json, craft_master_aliases.json, map_crafts.py, sync_craft_master.py, gen_craft_master_sql.py
- `test_cross_portal_craft_feed.py::test_off_is_404_and_a_bad_bearer_or_nonce_is_401`, 1 to 1: loop variants 6 to 1: every peer route admits through the one cross_portal_peer._admit, whose bad-nonce edges test_cross_portal_search_peer.py::test_off_is_404_and_a_bad_token_or_nonce_is_401 holds; off-is-404 and the wrong bearer stay for the feed
- `test_cross_portal_search_caller.py::test_an_unknown_sort_is_422_and_nothing_is_asked`, 3 to 1: exhaustive variants: one refused sort shows the 422 and that nothing is asked; relevance:asc (valid key and direction, refused by the relevance rule) stays
- `test_field_voices_portal_units.py::test_every_legal_floor_field_is_an_unlisted_placement`, 4 to 2: exhaustive variants: one never-field per entity (certificate.signatureImage, workshopPlan.designerSignature); the full never-field set is pinned to the contract by test_the_typed_transcripts_and_never_fields_are_the_contracts_and_name_real_fields; file stays (targeted.txt)
- `test_lgd_resolve.py::test_unknown_text_is_unmatched`, 1 to 1: loop variant cut: the empty-string pair dropped (None and unknown text stay)
- `test_map_coverage.py::test_only_the_content_admins_map_places`, 1 to 1: exhaustive roles 6 to 2 at the edge: ADMIN (lowest content admin) allowed, REGIONAL_DIRECTOR (ministry but not content admin) refused; the designer alias and delete refusals stay
- `test_map_coverage.py::test_only_the_ministry_reads_the_coverage_map`, 1 to 1: exhaustive roles: allowed cut from 4 to ASSISTANT_DIRECTOR (lowest ministry reader); refused designer and ADMIN (high rank, not ministry) stay
- `test_map_coverage.py::test_peer_timeout_and_bad_signature_are_unavailable`, 1 to 1: loop variant cut: both failures are the same PeerUnavailable path; bad signature stays
- `test_naming.py::test_a_new_s3_key_is_ascii_whatever_the_client_named_the_file`, 1 to 1: loop variants 6 to 2: non-ASCII, path characters and over-long names are already asserted on make_object_key by test_a_non_ascii_leaf_is_impossible; the blank and reserved-name edges stay

Kept although slow:

- `test_artisan_duplicates_remote_view.py::test_the_remote_view_looks_the_peer_up_by_the_stored_fingerprint`: failing_first proof (duplicate-pair-remote-view-stored-code); one case, the 8.3 s in dr_int_times is the failing-first job running it three times (fixed, reverted, fixed) with an app import each
- `test_map_crafts.py`: KEEP 2: the craft data migration leaves nothing to move and the seed loader never undoes an admin decision; the ~1.8 s setup is the real migrate-and-reseed against the database, not cuttable without rewriting the fixture

### Questionnaire

Deleted tests:

`test_questionnaire_artisan_set_scope.py`

- `test_the_recompute_is_idempotent_over_the_stored_rows`: same rule as test_the_migrations_rule_is_a_fixed_point_of_the_key_the_code_writes (pure, cheaper); on a freshly migrated CI database the stored rows are the code's own writes, so it re-checks the same fixed point
- `test_the_migration_recomputes_every_keyed_row_and_is_safe_to_re_run`: source-text read of the applied migration 20260920120000's SQL; an applied migration never re-runs and its effect is held by the fixed-point test

`test_questionnaire_audit_units.py`

- `test_deleting_an_interview_is_a_soft_delete_that_frees_its_set`: source-text read; the behaviour is driven at the route by test_interview_live_fixes.py::test_an_interview_is_soft_deleted_by_an_admin_and_restored_whole (403 for a non-admin, 204, 404 on read, the set freed for a fresh create, restore admin-only and INTERVIEW_SET_TAKEN)
- `test_require_live_record_refuses_a_soft_deleted_row`: internal helper exercised through GET /questionnaire/interviews/{id}, which test_interview_live_fixes.py::test_an_interview_is_soft_deleted_by_an_admin_and_restored_whole reads as 404 after the delete
- `test_taking_a_section_out_is_the_authors_or_an_admins`: source-text read; test_permission_matrix.py::test_nobody_else_edits_a_form sends PATCH /questionnaires/x1/sections/s1 {"isActive": false} as a non-author and asserts the refusal
- `test_a_forms_delete_restore_and_question_removal_are_the_authors_or_an_admins`: source-text read; test_permission_matrix.py::test_nobody_else_deletes_a_form (DELETE form, restore, DELETE question as a non-author) and test_questionnaire_soft_delete.py::test_the_author_deletes_lists_and_restores_their_own_form_and_nobody_else_does (stranger 403, owner refused on entry delete/restore) drive the same rules

`test_questionnaire_consolidation.py`

- `test_answers_from_every_interview_the_artisan_belongs_to_are_present`: summary counts only; test_same_question_answered_differently_keeps_both_and_flags_the_conflict reads both interviews' answers back

`test_questionnaire_dr_wiring.py`

- `test_the_readers_read_nothing_while_v2_is_off`: read-only helpers under the rollback switch (v2 defaults on); nothing is written or exposed while off, and test_v2_is_dark_when_switched_off_and_the_config_says_so holds the routes dark

`test_questionnaire_forms.py`

- `test_a_file_that_is_not_a_workbook_is_refused_with_a_sentence_a_designer_can_act_on`: copy/wording ("Save As"); a file openpyxl cannot read imports nothing; the parse refusal stays held by test_a_workbook_with_no_question_column_is_refused_rather_than_imported_empty
- `test_a_retired_question_cannot_collect_new_answers`: same rule as test_questionnaire_audit_units.py::test_a_retired_question_and_somebody_elses_answer_are_rejected_alone (QUESTION_RETIRED from save_answers, no database); the supersede retiring the original is read back by test_rewording_an_answered_question_supersedes_it_and_the_answer_keeps_its_words
- `test_the_workbook_of_somebody_elses_answers_is_not_a_public_download`: same 403 as test_questionnaire_interchange.py::test_the_question_set_is_open_to_any_designer_while_the_full_workbook_is_not; the owner's own download is driven by test_re_uploading_an_edited_workbook_supersedes_answered_and_retires_removed
- `test_a_question_with_a_real_answer_is_still_retired_rather_than_deleted`: same rule as test_deleting_an_answered_question_retires_it_and_keeps_the_answer and test_questionnaire_live_fixes.py::test_a_notes_only_answer_retires_its_question_on_every_removal_path (an answer typed in the app, DELETE retires)

`test_questionnaire_interchange.py`

- `test_a_question_set_carries_no_answers_and_no_respondent_names_anywhere_in_the_file`: cannot fail: _question_set_of blanked answers and notes and passed no respondent before the builder ran; test_the_question_set_served_by_the_api_carries_no_recorded_answer drives the real export of an answered form

`test_questionnaire_kinds.py`

- `test_coerce_accepts_silence_normalises_case_and_refuses_anything_else`: internal helper exercised through a public path: test_a_bad_kind_is_a_422_at_every_door drives coerce_kind's refusal at create, edit and upload; case folding is a formatter
- `test_a_create_with_sections_still_writes_the_whole_tree`: the create-with-sections happy path is the setup other files read back: test_questionnaire_reuse.py::test_editing_the_copy_leaves_the_original_alone reads the second question of section one and the question of section two of a two-section create

`test_questionnaire_reuse.py`

- `test_editing_the_original_leaves_the_copy_alone`: same independence rule as test_editing_the_copy_leaves_the_original_alone, which edits, supersedes and retires on the copy and reads the source back; shared rows or lineage would fail it in either direction
- `test_a_target_that_does_not_exist_is_a_404_and_writes_nothing`: same 404 branch as test_reuse_into_a_workshop_the_account_cannot_write_to_is_refused (a target the caller cannot open), which also reads back that nothing was written
- `test_a_source_the_caller_cannot_even_see_carries_no_fieldwork_across`: same rule as test_the_copy_arrives_with_no_sitting_and_no_answer: a copy never carries sittings or answers for anyone, read back from the response report and the stored copy

`test_questionnaire_unify.py`

- `test_lineage_is_the_root_of_the_supersede_chain_and_the_code_is_frozen`: internal helper of the unify script exercised through its public path: test_the_migration_dry_runs_applies_repeats_and_undoes_exactly (check_applied) asserts lineage and frozen display codes on the applied rows for the f1q2->f1q2b and g2->g2b chains

`test_questionnaire_unify_migration_db.py`

- `test_the_shared_tables_and_the_view_exist`: schema shape: every v2 database test reads and writes these tables (test_questionnaire_dr_v2_db.py, test_attaching_a_form_binds_it_and_the_form_resolves), and the schema is held by test_questionnaire_schema_parity.py
- `test_a_new_global_question_gets_a_lineage_and_the_override_keeps_three_states`: the lineage trigger is read back by test_questionnaire_dr_v2_db.py (seeded questions' lineageId carries the answers), lineage and display code by test_questionnaire_unified_authoring.py::test_authoring_writes_the_instrument_tables_and_never_the_old_ones, the section-status enum by test_questionnaire_unify.py check_deferred

`test_questionnaire_write_path_access.py`

- `test_a_stranger_cannot_start_a_sitting_on_a_form_attached_to_another_workshop`: same refusal as test_the_gate_is_the_grant_and_revoking_it_stops_the_writes_too, which refuses a sitting from a designer without the grant before and after it and reads back that neither was written
- `test_nothing_a_stranger_sends_reaches_the_workshops_report`: the refused sitting is never written (test_the_gate_is_the_grant_and_revoking_it_stops_the_writes_too reads the sittings back), so the report has nothing to print

Cases cut:

- `test_questionnaire_audit_units.py::test_every_interview_reader_filters_deleted_rows`, 12 to 11: source-text read; list_interviews' deleted filter cut because test_interview_live_fixes.py::test_an_interview_is_soft_deleted_by_an_admin_and_restored_whole lists and trashes a deleted interview; the other 11 readers have no behavioural test, kept as sole guard (see notes)
- `test_questionnaire_dr_wiring.py::test_the_gate_reads_the_subjects_and_the_design_workshop`, 5 to 4: exhaustive variants: an artisan's grant alone allowing is the default-allow case again; kept nothing recorded (allow), artisan refusal, workshop refusal over an artisan grant, recording refusal over a workshop grant

Helpers removed with their last user:

- `test_questionnaire_artisan_set_scope.py`: `_source, _REPO, re, Path`: lost their last user with the migration-text test
- `test_questionnaire_interchange.py`: `ANSWERED_FORM, _question_set_of, build_question_set_workbook import`: lost their last user
- `test_questionnaire_kinds.py`: `coerce_kind import`: lost its last user
- `test_questionnaire_unify_migration_db.py`: `pytest import`: lost its last user

Kept although slow:

- `test_questionnaire_unify.py::test_the_migration_dry_runs_applies_repeats_and_undoes_exactly`: 13.8 s call; the only proof that the unify migration dry-runs, applies, repeats as a no-op and undoes byte for byte, with two unify migrations still in prisma/deferred; one test, no deletion-only speed-up

### Shared trees: transcription, data explorer units, field voices, questionnaire, archive

Deleted tests:

`test_consent_ledger.py`

- `test_the_migration_is_additive_and_safe_to_run_twice`: source-text read of a migration on main since 2026-10-19 and applied in production; it fails only if that shipped file is edited

`test_cross_portal_field_voices.py`

- `test_the_respondent_sections_questions_are_listed_with_their_numbers_scrubbed`: same rule at two layers: test_field_voices_units.py::test_a_take_that_answers_an_identity_question_is_listed_with_its_numbers_scrubbed, and the identity take of test_every_recording_with_a_transcript_and_a_craft_is_listed_with_only_the_legal_floor_scrubbed; saves one seeded world and refresh

`test_data_explorer_filters_units.py`

- `test_drop_empty_counts_hidden_and_keeps_a_selected_record_without_media_filters`: display: hidden-folder counts; test_data_explorer_filters_db.py::test_filters_narrow_the_tree_counts_contents_browse_tables_and_transcripts asserts hidden at the route
- `test_browse_where_maps_each_dimension_onto_each_record_type`: internal where-clause repr; the browse route with craftIds/statuses/recordTypes is driven in test_data_explorer_filters_db.py
- `test_search_wheres_narrow_every_record_kind`: same scope-kept narrowing as test_search_wheres_follow_record_types_and_has_transcript, which stays
- `test_new_filters_round_trip_and_are_named`: facet labels are copy; the round trip is test_as_query_round_trips
- `test_peer_rows_carry_the_portal_chip_and_the_remote_link`: portal chip label is copy; the remote href is asserted through peer.explore in test_peer_explore_states
- `test_record_types_limit_which_kinds_are_listed`: internal where-clause helper; browse with recordTypes and hasTranscript is driven at the route in test_data_explorer_filters_db.py::test_record_type_and_has_transcript_reach_the_tree_browse_transcripts_tables_and_search

`test_data_explorer_sort_units.py`

- `test_relevance_sorts_descending_only`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_folders_stay_first_and_ties_break_by_name_then_id`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_missing_values_sort_last_in_either_direction`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_recorded_falls_back_to_created_and_folders_use_their_record_date`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_name_descending_reverses_the_case_folded_order`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_type_size_status_and_facets_compare_their_own_values`: display ordering, not a kept kind; test_data_explorer_sort_db.py::test_every_tree_sort_key_orders_the_whole_folder_across_pages orders name ascending, recorded descending and duration ascending at the route and stable ties are test_paging_a_sorted_list_never_repeats_or_skips
- `test_available_offers_only_what_means_something_here`: display: which sort options the menu offers
- `test_every_route_key_is_a_known_key_with_a_default_direction`: constants consistency of the sort key tables; test_parse_reads_key_and_direction reads a default direction

`test_data_explorer_units.py`

- `test_totals_count_files_and_bytes_per_type_and_flag_unknown_sizes`: display arithmetic of the download estimate; stats by type are asserted at the route in test_data_explorer_filters_db.py
- `test_include_tokens_parse_from_a_query_string_or_a_list`: trivial parser with no rule behind it
- `test_the_signing_cache_never_grows_past_its_bound`: performance: memory bound of a cache
- `test_a_capped_sheet_note_row_is_not_searched`: display detail of table search; test_table_search_matches_every_word_across_all_rows_not_the_preview stays
- `test_preview_transcript_cells_are_cut_and_other_cells_are_not`: display: preview cell truncation
- `test_sheets_are_picked_by_name_ignoring_case`: trivial helper with no branch worth a test
- `test_the_zip_writer_holds_one_file_at_a_time`: performance: peak memory under tracemalloc; readability and collisions stay in test_the_streaming_zip_is_readable_and_names_collisions
- `test_a_deep_tree_is_walked_level_by_level_and_cut_at_the_depth_cap`: variant of the walk cap; test_the_walk_stops_at_the_file_cap_and_says_so keeps the cut-and-say-so rule
- `test_one_walk_loads_a_shared_lookup_once`: performance: lookup count of the per-walk memo
- `test_a_failed_lookup_is_not_remembered`: internal helper (per-walk memo) detail
- `test_a_thumbnail_is_a_small_webp_and_never_the_original`: rendering detail of a derived thumbnail (regenerated on a miss)
- `test_aac_audio_is_copied_and_anything_else_is_encoded`: internal ffmpeg argument detail; the conversion fallback and ceiling tests drive downloads
- `test_an_empty_folder_bundle_says_so`: copy: the note file of an empty bundle
- `test_browse_by_workshop_reaches_tools_and_artisans_through_membership`: asserts equality between where-clause helpers (internal); the tool reached through a linked artisan is test_data_explorer_db.py::test_browse_by_workshop_lists_a_tool_reached_only_through_a_linked_artisan, which data1 keeps for this reason
- `test_a_plain_media_download_falls_back_to_the_original_unless_told_not_to`: mock-only: asserts the arguments a fake was called with
- `test_a_records_media_is_found_by_its_key_or_its_tag`: internal where-clause helper
- `test_browse_labels_match_the_web_rows`: copy: row labels
- `test_the_visibility_check_reads_ids_only`: performance: query shape (group_by on ids, take); visibility itself is test_a_transcript_page_keeps_filling_until_it_is_full_for_a_narrow_viewer
- `test_has_transcript_reads_the_cheap_flag_before_any_text`: performance and internal helper
- `test_a_thumbnail_is_shrunk_before_it_is_turned_upright_or_converted`: performance and rendering detail of a derived thumbnail
- `test_a_thumbnail_waits_a_bounded_time_for_the_render_slot`: performance: render-slot concurrency wait
- `test_file_facts_read_from_extra_metadata_and_only_when_whole`: display: pixel and page facts
- `test_only_unmeasured_images_and_pdfs_are_measured`: internal helper of the display facts; the parser bounds stay as failing-first proofs
- `test_image_size_and_pdf_pages_are_read_from_the_file`: happy path repeated inside test_a_bomb_or_broken_image_is_unknown_and_never_raises and test_a_pdf_claiming_absurd_pages_or_broken_is_unknown_and_never_raises

`test_data_explorer_web_contract.py`

- `test_the_schema_check_catches_a_review_sent_as_a_word`: tests the file's own schema-drift helper, not the server; test_the_overview_the_server_sends_matches_the_shared_schema fails for a review sent as a word

`test_field_voices_units.py`

- `test_the_directory_reads_no_place_finer_than_district_and_no_date_of_birth`: source text: substring checks on an SQL constant plus a removed-function check; a page naming a never-sent key is refused (test_a_page_with_a_never_sent_key_is_refused_before_it_is_signed) and the DB scenarios assert no number, pincode or address reaches an answer
- `test_a_tombstone_written_after_the_batch_was_read_is_never_turned_back_live`: internal helper ledger.planned, exercised through ledger.write_outcomes by test_cross_portal_field_voices.py::test_a_tombstone_written_while_a_batch_was_evaluated_stays_gone

`test_transcript_contract.py`

- `test_the_example_bodies_validate`: framework behaviour: Pydantic validating bodies written in the test, not bodies a client sends (the Checks job 'Every client request body validates against its backend model' checks the Android ones)
- `test_the_english_route_body_and_the_view_fields_are_in_the_contract`: asserts the shared contract file against literals (no server value compared) plus Pydantic on a hand-written body

`test_transcript_export.py`

- `test_a_withheld_recording_has_no_words_in_any_row`: same rule at two layers: test_transcript_export_db.py::test_a_refused_recording_exports_no_words_anywhere loads a refused recording from the consent ledger and checks turns, summary, quotes, glossary and the manifest are empty

`test_transcription_workdir.py`

- `test_only_our_prefixes_are_handed_out`: internal guard of the prefix rule; which files the sweep removes is test_a_sweep_removes_only_our_stale_entries

Cases cut:

- `test_cross_portal_field_voices.py::test_off_is_404_and_a_wrong_bearer_or_nonce_is_401`, 1 to 1: loop variant cut: a short nonce takes the same length check as a missing one; missing bearer, wrong bearer and missing nonce stay on all three routes
- `test_data_explorer_filters_units.py::test_bad_values_answer_422`, 5 to 3: exhaustive variants: one unknown enum value, a malformed date and a reversed range stay; statuses=DONE and portals=elsewhere take the same unknown-value branch as mediaTypes=MOVIE
- `test_data_explorer_sort_units.py::test_parse_reads_key_and_direction`, 5 to 3: exhaustive variants: the default, an explicit direction and a key's default direction stay; blank and upper-case direction went
- `test_data_explorer_sort_units.py::test_parse_refuses_anything_off_the_allow_list`, 6 to 3: exhaustive variants: an unknown key, an unknown direction and an injection-shaped value stay; three more unknown keys went
- `test_field_voices_units.py::test_a_cursor_the_portal_did_not_issue_is_refused`, 5 to 3: exhaustive variants: a forged signature, a missing signature and an over-long cursor stay; a prefixed body and an empty cursor take the signature and length branches again
- `test_field_voices_units.py::test_identity_documents_signatures_and_bank_details_are_the_images_withheld`, 16 to 5: eleven captions here are also cases of the shared identityImage vectors (test_the_legal_floor_image_pattern_holds_the_vectors) with the same verdict; the file-name argument, withheld and kept, and the three over-match guards not in the vectors (riverbank, Rupinder, Opening) stay
- `test_media_transcribe_choice.py::test_the_queue_gate_lets_video_through_and_never_adds_a_job_nobody_asked_for`, 6 to 3: exhaustive variants: a requested video is queued, an unrequested recording is not and a requested image is not; AUDIO requested, VIDEO unrequested and PDF requested repeat those branches
- `test_odia_script.py::test_the_exceptions`, 24 to 3: exhaustive variants over the mapping table: one case per conversion branch stays (a consonant with a combining nukta, a table exception for ya, a zero-width joiner passed through); the plain offset mapping is test_the_production_turn_becomes_odia_script and the no-Devanagari return is test_it_is_idempotent
- `test_odia_store.py::test_other_languages_are_never_touched`, 5 to 2: exhaustive variants: Hindi detected and Marathi with an auto hint stay; the other non-Odia hints repeat the branch, and test_odia_script.py::test_results_convert_only_for_odia loops over them

Helpers removed with their last user:

- `test_consent_ledger.py`: `MIGRATION,BACKEND`: constants and the re/Path imports lost their last user
- `test_data_explorer_sort_units.py`: `_folder,_names`: helpers lost their last user
- `test_data_explorer_units.py`: `tracemalloc`: import lost its last user
- `test_transcript_contract.py`: `VIEW`: constant and the pytest and schema-body imports lost their last user

Kept although slow:

- `test_cross_portal_field_voices.py`: privacy of the peer feed (scrubbing, withdrawal, deletion, neutral copies) on a real database; most of the time is the seeded world and refresh each scenario repeats, owned by the shared _scenario helper
- `test_cross_portal_field_voices.py::test_a_held_ledger_lock_answers_busy`: kept: the 503 Busy reply with Retry-After is contract.DETAIL_BUSY, what the consumer retries on; it costs a second query engine and a 1 s lock wait
- `test_data_explorer_units.py`: 11.86 s DR / 6.31 s FR in the DB shard against 0.28 s in the no-DB job for the same file: the cost is per-test overhead in the DB shard, not the bodies; 24 tests went, the failing-first proofs and the permission, consent, zip-slip, SVG, bomb and export tests stay
- `test_paid_ai_allowance.py`: money: hourly and portal-wide allowances, drafting and measurement spend, three failing-first proofs; 5.34 s in the DB shard against 0.01 s without a database, so the time is shard overhead, not the bodies
- `test_questionnaire_filters_db.py`: one seeded world per test: session and recording lists filter and page to the last row, sort toggle and legacy cursors, sha lookup, whole-session takes with 409/403
- `test_transcript_db.py`: targeted.txt; the pipeline end to end, budget alert and pause once, removed recordings and refused consent ship nothing, English edits need rights
