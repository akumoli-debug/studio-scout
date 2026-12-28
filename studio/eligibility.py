"""Hard suppression policy shared by research, contact and call-review paths."""


FLAGS = ("do_not_contact", "opt_out", "external_opt_out", "suppressed", "consent_withdrawn")


def suppressed(record):
    """Recognize every supplied veto. Nulls, numbers and strings are not explicit clearance.

    Each route still requires its positive permission fields. Public research rows may
    lack a recipient and are never a substitute for a reviewed contact record.
    """
    from . import suppression
    return (("consent" in record and record["consent"] is not True)
            or any(flag in record and record[flag] is not False for flag in FLAGS)
            or suppression.suppressed(record))
