% Inputs are admitted geometric candidates and distance errors in integer mm.
% A candidate ID identifies a visit, not just a target record.
better(I) :- cost(I,A), cost(J,B), B<A.
best(I) :- cost(I,A), not better(I).
close(I,J) :- best(I), cost(I,A), cost(J,B), gap(G), I!=J, B<=A+G.
contested :- close(I,J).
present :- cost(I,A).
unresolved :- not present.
proposal(I) :- best(I), not contested.
gap(500).
cost(0,125).
cost(1,625).
