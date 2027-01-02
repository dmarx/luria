% luria/logic/invariants.lp
% facts: schema documents
% What a relation asserts, checked against what the fields say (#214).
% Needs relations.lp for held/4. See luria/invariants.py for the findings'
% meaning; this program decides which pairs and lines they are.

% ── a relation's own invariant: the pairs it joins ──────────────────────
rel_pair(S, F, X, Y) :- ref_invariant(S, F, _), held(S, F, X, Y), X <= Y.
rel_pair(S, F, Y, X) :- ref_invariant(S, F, _), held(S, F, X, Y), Y < X.
rel_shares(S, F, A, B) :- rel_pair(S, F, A, B), ref_invariant(S, F, I),
                          holds(A, I, V), holds(B, I, V).
unbound_relation(S, F, A, B) :- rel_pair(S, F, A, B), not rel_shares(S, F, A, B).

% ── a chain's invariant: every edge it walks, spine and sibling alike ───
walks(N, F) :- chain_relation(N, F, _).
walks(N, F) :- chain_sibling(N, F).
near_by(N, F, A, B) :- chain(N, S), chain_invariant(N, _), walks(N, F),
                       held(S, F, A, B), doc(A, S), doc(B, S).
% A walked pattern (#371) is an edge by its two ends; `pattern_edge/3`
% comes from the lowered `patterns:` solved alongside, absent otherwise.
near_by(N, P, A, B) :- chain(N, S), chain_invariant(N, _), walks(N, P),
                       pattern_edge(P, A, B), doc(A, S), doc(B, S).
near(N, A, B) :- near_by(N, _, A, B).
near(N, A, B) :- near(N, B, A).

chain_pair(N, A, B) :- near(N, A, B), A <= B.
chain_shares(N, A, B) :- chain_pair(N, A, B), chain_invariant(N, I),
                         holds(A, I, V), holds(B, I, V).
unbound_edge(N, A, B) :- chain_pair(N, A, B), not chain_shares(N, A, B).

% ── and the line: one holding no value common to every member ───────────
% The spine makes the line. A document on no spine is a member of every
% line it is a sibling of, with the off-spine documents it is joined to; one
% on another line's spine shows alongside here and is no member (#210).
step(N, A, B) :- near_by(N, F, A, B), chain_relation(N, F, _).
step(N, A, B) :- step(N, B, A).
beside(N, A, B) :- near_by(N, F, A, B), chain_sibling(N, F).
beside(N, A, B) :- beside(N, B, A).
on_spine(N, A) :- step(N, A, _).
loner(N, A) :- beside(N, A, _), not on_spine(N, A).

reach(N, A, A) :- on_spine(N, A).
reach(N, A, C) :- reach(N, A, B), step(N, B, C).
reach(N, A, A) :- loner(N, A).
reach(N, A, C) :- reach(N, A, B), loner(N, B), beside(N, B, C), loner(N, C).
group(N, R, A) :- reach(N, A, _), R = #min { B : reach(N, A, B) }.

joins(N, G, R) :- group(N, G, A), loner(N, A), beside(N, A, B),
                  on_spine(N, B), group(N, R, B).
member(N, R, A) :- group(N, R, A), on_spine(N, A).
member(N, R, A) :- group(N, G, A), loner(N, A), joins(N, G, R).
member(N, G, A) :- group(N, G, A), loner(N, A), not joins(N, G, _).
common(N, R) :- member(N, R, R), chain_invariant(N, I), holds(R, I, V),
                #count { M : member(N, R, M), not holds(M, I, V) } = 0.
unbound_line(N, R) :- member(N, R, R), not common(N, R).

#show unbound_relation/4.
#show unbound_edge/3.
#show unbound_line/2.
#show member/3.
