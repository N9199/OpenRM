% Finite stratified program for a single query point q(day,revision).
% Integer days, string IDs and stringified integer measurements.
withdrawn(I) :- q(D,N), cut(I,T,L,H), T<=N, L<=D, D<H.
live(I) :- q(D,N), fact(I,T,L,H), T<=N, L<=D, D<H, not withdrawn(I).
edge(O,I,E) :- link(I,O,E), live(I), live(O).
target(O,E) :- edge(O,_,E).
attached(O) :- target(O,_).
ambiguous(O) :- target(O,E), target(O,F), E!=F.
unassigned(O) :- obs(O,_,_,_,_,_), live(O), not attached(O).
support(E,P,U,S,V,R,O) :- obs(O,P,U,S,V,R), target(O,E), not ambiguous(O).
val(E,P,U,S,V) :- support(E,P,U,S,V,_,_).
conflict(E,P,U,S) :- val(E,P,U,S,V), val(E,P,U,S,W), V!=W.
single_value(E,P,U,S) :- val(E,P,U,S,_), not conflict(E,P,U,S).
context(I) :- annotation(I), live(I).
