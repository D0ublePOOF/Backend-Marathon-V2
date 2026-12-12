from app.plans.apply import apply
from app.plans.recover import recover
from app.plans.stage import stage

PLAN_OPERATIONS = {"stage_handover": stage, "apply_handover": apply, "recover_handover": recover}
