import pytest

pytest.register_assert_rewrite("historical_contracts", "new_scenarios")
from historical_contracts import (
    test_seeded_weight_and_reset,
    test_only_one_recovery_docket,
    test_invalid_batch_frees_original_customer_budget,
    test_traffic_print_batch_contract,
    test_traffic_delta_atomic_batch,
    api,
    backend,
)
from new_scenarios import (
    test_deposit_tariff_crosses_shift_and_station,
    test_counterfoil_replays_canonical_predecessor_sets,
    test_first_ready_job_uses_deadline_then_filing_order,
    test_partial_print_resumes_across_row_boundaries,
    test_refused_segment_does_not_spend_or_own_run_number,
    test_substitute_slips_release_each_required_group,
    test_lost_receipt_propagates_through_delivery_chain,
    test_busy_spool_reprints_only_one_delivery,
    test_business_return_is_charged_without_infrastructure_fault,
    test_segment_settled_after_closing_keeps_delivered_prefix,
    test_recovery_period_does_not_consume_offline_order,
    test_book_scope_and_unfiled_predecessor,
)
