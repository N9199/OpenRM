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
fact("candidate",1,739975,739986).
annotation("candidate").
fact("field",2,739975,739986).
obs("field","east_eaves_above_ground","mm","east-wall-1","8400","survey1").
fact("original",2,739975,739986).
link("original","field","A").
fact("copy",3,739975,739986).
obs("copy","east_eaves_above_ground","mm","east-wall-1","8400","survey1").
fact("other",3,739975,739986).
obs("other","east_eaves_above_ground","mm","east-wall-1","9000","survey2").
fact("peak",3,739975,739986).
obs("peak","peak_above_ground","mm","roof","10600","survey1").
fact("copy-A",3,739975,739986).
link("copy-A","copy","A").
fact("other-A",3,739975,739986).
link("other-A","other","A").
fact("peak-A",3,739975,739986).
link("peak-A","peak","A").
fact("new",4,739975,739986).
link("new","field","B").
fact("copy-B",4,739975,739986).
link("copy-B","copy","B").
cut("original",5,739975,739982).
cut("copy-A",5,739975,739982).
fact("split",6,739984,739985).
annotation("split").
q(739976,4).
