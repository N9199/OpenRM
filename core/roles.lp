% Each target needs a comparison for every required dimension.
% Missing evidence is neither agreement nor contradiction.
dimension(property_role).
dimension(corridor).
dimension(bracket).
dimension(side).
dimension(level).
dimension(scope).
blocked(X) :- candidate(X), dimension(D), disagree(X,D).
unknown(X) :- candidate(X), dimension(D), not agree(X,D), not disagree(X,D).
possible(X) :- candidate(X), not blocked(X).
eligible(X) :- possible(X), not unknown(X).
pending :- possible(X), unknown(X).
multiple :- eligible(X), eligible(Y), X != Y.
found :- eligible(X).
outcome(ambiguous) :- multiple.
outcome(review) :- pending, not multiple.
outcome(proposal) :- found, not multiple, not pending.
outcome(unresolved) :- not found, not pending.
