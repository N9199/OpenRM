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
candidate(0).
agree(0,property_role).
agree(0,corridor).
agree(0,bracket).
agree(0,side).
agree(0,level).
agree(0,scope).
candidate(1).
agree(1,property_role).
agree(1,corridor).
agree(1,bracket).
agree(1,side).
agree(1,scope).
