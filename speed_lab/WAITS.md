# Measuring observed delays

For a separately authorized internal review, pass the same in-memory snapshot used in the [studio scoping ledger](../licensing/SCOPE.md). Reconcile aliases and parent companies first. Use one anonymous group per contracting company. Keep public records and all simulations out of this review.

~~~python
from studio.licensing import waits

report = waits.review(snapshot)
offer_to_signature = report["intervals"]["commercial_offer_to_signed"]
~~~

The [read-only diagnostic](../studio/licensing/waits.py) applies all existing scope checks, rejects conflicting group records and counts identical repeats once. It returns aggregates only. It cannot approve, contact, update a policy or write records.

| Interval | What to investigate |
| --- | --- |
| Confirmed scope to commercial offer | Who still needs to approve the buyer’s terms or budget? |
| Commercial offer to signature | Which commercial, technical, rights or scheduling questions remain unresolved? |
| Signature to accepted delivery | Where did preparation, transfer, reproduction or final review take time? |

Each interval shows the number completed and their median calendar days. For records with a start and no recorded endpoint, inspect the count, median age and maximum age as of the snapshot. Check the underlying evidence before assigning a cause. A missing milestone could reflect a paused case, a decision to stop or incomplete records. No clock starts without a dated start. Empty samples yield null durations. Same-day completion takes zero days.

Use `scope_to_acceptance` for the overall measured span after scope confirmation. Adding stage medians can be misleading because different groups reach different milestones. The optional `seller_quote_to_signed` measure overlaps the other intervals. Early introductions and time before scope confirmation remain unmeasured.
