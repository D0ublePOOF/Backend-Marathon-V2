from app.filing.record_check import filing_numbers
from app.filing.mail_check import attachments_agree
from app.filing.vote_check import votes_agree
from app.filing.revision_check import matching_revision


def validate(packet):
    timeline, dispatch = packet["main"], packet["posting"]
    filing_numbers(packet)
    matching_revision(timeline, dispatch)
    attachments_agree(timeline, packet["enclosures"])
    votes_agree(timeline, packet["reviews"])
