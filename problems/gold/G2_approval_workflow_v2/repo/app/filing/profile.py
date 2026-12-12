from app.assets import catalog
from app.filing.profile_guard import verify_profile


def filing_profile():
    return verify_profile(catalog("dossier"))
