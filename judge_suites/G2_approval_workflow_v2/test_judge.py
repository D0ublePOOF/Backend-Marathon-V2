import pytest

pytest.register_assert_rewrite("historical_contracts", "new_scenarios")
from historical_contracts import (
    test_new_edition_and_older_inflight,
    test_reopened_case_preserves_envelopes_per_round,
    test_dispatch_rolls_back_if_a_later_signature_is_misdirected,
    test_compare_actual_publication_history_and_duplicate_caption,
    test_excerpt_dispatch_cross_section,
    classes,
    office,
    archive_server,
    archive,
)
from new_scenarios import (
    test_cut_belongs_to_original_envelope,
    test_signature_must_fit_original_revision,
    test_caption_occurrence_survives_new_edition,
    test_target_all_adds_only_missing_signers,
    test_changed_roster_may_block_entire_transfer,
    test_new_any_uses_first_eligible_original,
    test_original_must_not_be_a_transferred_stamp,
    test_seal_reprinted_after_target_changes,
    test_transfer_race_has_one_archival_event,
    test_target_refile_uses_its_current_round_only,
)
