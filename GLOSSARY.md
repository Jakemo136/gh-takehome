# Order intake

Turning a faxed DME order PDF into a saved Order whose values a person can trust or knows to check.

## Language

**Order**:
One DME order document's patient and ordering provider details, owned by one User.
_Avoid_: Record, intake, submission

**User**:
The person who uploads documents and owns the Orders created from them.
_Avoid_: Account, customer, client

**Field**:
One of the five values an Order holds: patient first name, patient last name, patient date of birth, ordering provider name, ordering provider NPI.
_Avoid_: Attribute, property

**Occurrence**:
One place in the document where a value for a Field appears, as printed, with the extractor's Confidence in it.
_Avoid_: Match, hit, mention

**Ordering provider**:
The practitioner who prescribes and signs the order. Clinicians named only in supporting notes, such as a referring physician, are not the Ordering provider.
_Avoid_: Prescriber, referring physician, doctor

**Confidence**:
The extractor's own 0-1 score for an Occurrence. Uncalibrated.
_Avoid_: Accuracy, probability, certainty

**Flag**:
The marker that a Field needs human review. An Order needs review when any of its Fields is Flagged. A Flag never changes a value.
_Avoid_: Error, warning, correction, flag code

**Reason**:
One plain sentence saying why something was Flagged, written for the person reviewing it.
_Avoid_: Code, error message

**Check**:
A fixed rule applied to a value that Flags it, with a Reason, when the value fails.
_Avoid_: Validation, verification

**NPI**:
The 10-digit National Provider Identifier of the ordering provider.
_Avoid_: Provider ID, provider number
