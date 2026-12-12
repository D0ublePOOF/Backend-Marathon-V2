"""Scored contracts for the newsroom and the signed print proof."""
from compat_contracts import (
    linked, desks_session, desks, archive_file,
    test_mixed_byte_and_scalar_desks,
    test_seeded_native_concordance,
    test_cross_process_parallel_edition,
    test_native_process_upgrade_failure_keeps_work_pending,
    test_parallel_repair_window_reclaims_equal_deadline_and_rejects_old_redelivery,
    test_batch_preflight_rolls_back_all_and_keeps_late_editions_searchable,
    test_proof_modes_reconstruct_both_historical_texts,
    test_anchor_index_after_splice,
)
from press_cases import (
    test_press_archived_tape_identity,
    test_press_quotes_overlap,
    test_press_hidden_cycle_is_not_filed,
    test_press_pinned_sources_not_heads,
    test_press_disagreeing_full_witnesses,
    test_press_nested_layout_boundaries,
    test_press_map_segments_trimmed,
    test_press_reverse_finds_complete_copies,
    test_press_mirrored_corrections,
    test_press_clipped_requires_unambiguous_copies,
    test_press_seam_and_stale_text,
    test_press_overlaps_across_repeats,
    test_press_racing_edition_and_tickets,
    test_press_impression_folded_pages,
    test_press_concordance_uses_frozen_native_boundaries,
)
