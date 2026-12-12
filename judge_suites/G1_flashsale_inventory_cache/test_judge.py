import pytest

pytest.register_assert_rewrite("historical_contracts", "new_scenarios")
from historical_contracts import (
    test_last_items_shared_between_stations,
    test_receipt_payload_survives_reopen,
    test_failed_sheet_leaves_both_stations_and_skus_unchanged,
    test_two_staged_closes_cannot_rebase_each_other,
    sites,
    hosts,
)
from new_scenarios import (
    test_arrival_requires_filed_shipment,
    test_return_claim_shared_by_two_stations,
    test_failed_manifest_releases_every_carton,
    test_local_carton_coordinates_credit_stock_once,
    test_reweigh_covers_adjacent_hold_slices,
    test_reweigh_obeys_parent_and_is_atomic,
    test_filed_counterfoil_survives_reopen,
    test_one_piece_cannot_leave_hold_twice,
    test_return_ticket_namespace_and_bag_scope,
)
