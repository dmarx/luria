% luria/logic/consistency.lp
% Declarations in luria.yaml that cannot mean what they say, across schemes
% and chains. Each derived atom is one refusal; luria/consistency.py words it
% and raises the first in the order the loader has always checked them.
%
% Facts: scheme/1, remote/1, ref/2, ref_target/3, ref_converse/3,
% ref_many/2, ref_derived/2, ref_invariant/3, nameable/2 (every field a
% scheme can hold),
% role_successor/2, role_retires_on/2, role_influence/2, role_active/2,
% role_also_citable/2, status_word/2, and
% per raw
% chain: chain_scheme/2, chain_facet/2, chain_walks/3 (relation or sibling),
% chain_output/1, chain_invariant/2; and per pattern: pattern/1,
% pat_node/4 (pattern, path, position, label — path 0 is the match, 1.. each
% WHERE NOT), pat_hop/6 (pattern, path, hop, near position, far position,
% field), pat_closure/3, pat_prop/4, pat_ends/3 (first and last label),
% pat_hops/2, and for an outline page pat_facet/2 (each `facet_by`) and
% pat_shown/2 (the label of each named node); role_label/1 for each role a
% pattern may stand on (`roles:`).

% ── references ──────────────────────────────────────────────────────────
% A reference may only name a scheme or a remote that is declared.
unknown_target(S, F, T) :- ref_target(S, F, T), not scheme(T), not remote(T).

% A converse lives on the scheme the field's codes land in, points back,
% names this field as its own converse, and both sides take several codes.
pair(S, F, B, T) :- ref_converse(S, F, B), ref_target(S, F, T), scheme(T).
converse_missing(S, F, T) :- pair(S, F, B, T), not ref(T, B).
converse_elsewhere(S, F, T) :- pair(S, F, B, T), ref(T, B),
                               not ref_target(T, B, S).
converse_unrequited(S, F, T) :- pair(S, F, B, T), ref(T, B),
                                not ref_converse(T, B, F).
converse_single(S, F, T, S, F) :- pair(S, F, B, T), ref(T, B),
                                  not ref_many(S, F).
converse_single(S, F, T, T, B) :- pair(S, F, B, T), ref(T, B),
                                  not ref_many(T, B).

% A derived side is computed from its converse, so it needs one; a
% self-converse relation is both of its sides and cannot be derived; and
% exactly one side of a directed pair may be.
has_converse(S, F) :- ref_converse(S, F, _).
derived_unpaired(S, F) :- ref_derived(S, F), not has_converse(S, F).
derived_self(S, F) :- ref_derived(S, F), pair(S, F, F, S).
derived_both(S, F, T) :- pair(S, F, B, T), ref_derived(S, F),
                         ref_derived(T, B), S < T.
derived_both(S, F, S) :- pair(S, F, B, S), ref_derived(S, F),
                         ref_derived(S, B), F < B.

% A relation's invariant has to be a field both of its ends can hold.
invariant_unheld(S, F, S) :- ref_invariant(S, F, I), not nameable(S, I).
invariant_unheld(S, F, T) :- ref_invariant(S, F, I), ref_target(S, F, T),
                             T != S, scheme(T), not nameable(T, I).

% ── roles ───────────────────────────────────────────────────────────────
% A role points at something declared; it never declares it. The successor
% role names a reference the scheme declares; the retiring role names a word
% its status vocabulary holds.
successor_undeclared(S, F) :- role_successor(S, F), not ref(S, F).
retires_unknown(S, W) :- role_retires_on(S, W), not status_word(S, W).
influence_undeclared(S, F) :- role_influence(S, F), not ref(S, F).
% The citable role names words besides the active one, and never the retiring
% one: in force is implied, and replaced is what the citation check is for.
citable_unknown(S, W) :- role_also_citable(S, W), not status_word(S, W).
citable_active(S, W) :- role_also_citable(S, W), role_active(S, W).
citable_retired(S, W) :- role_also_citable(S, W), role_retires_on(S, W).

% ── chains ──────────────────────────────────────────────────────────────
chain_unknown(N) :- chain_scheme(N, S), not scheme(S).
facet_unheld(N, X) :- chain_facet(N, X), chain_scheme(N, S), scheme(S),
                      not nameable(S, X).
% A chain walks references or patterns, and only within its own scheme.
walk_undeclared(N, K, F) :- chain_walks(N, K, F), chain_scheme(N, S),
                            scheme(S), not ref(S, F), not pattern(F).
walk_leaves(N, K, F) :- chain_walks(N, K, F), chain_scheme(N, S),
                        ref_target(S, F, T), T != S.
walk_pattern_ends(N, K, P) :- chain_walks(N, K, P), pattern(P),
                              chain_scheme(N, S), scheme(S),
                              not pat_ends(P, S, S).
walk_pattern_still(N, K, P) :- chain_walks(N, K, P), pat_hops(P, 0).
output_missing(N) :- chain_scheme(N, S), scheme(S), not chain_output(N).
chain_invariant_unheld(N, I) :- chain_invariant(N, I), chain_scheme(N, S),
                                scheme(S), not nameable(S, I).

% ── patterns ────────────────────────────────────────────────────────────
% Every label a scheme; every hop a reference declared on the node the arrow
% leaves, able to land on the node it reaches; a closure within one scheme;
% every property a field the node's scheme can hold; and no pattern named
% like a reference, so a name a chain walks means one thing.
pattern_label_unknown(P, W, I) :- pat_node(P, W, I, L), not scheme(L),
                                  not role_label(L).
% An alternation's fields are read per variant: a variant follows the ones
% its scheme declares, and is refused only when it holds none of them.
pattern_hop_held(P, W, H) :- pat_hop(P, W, H, Near, _, F),
                             pat_node(P, W, Near, S), ref(S, F).
pattern_hop_held(P, W, H) :- pat_hop(P, W, H, _, _, "CITES").
pattern_hop_undeclared(P, W, H) :- pat_hop(P, W, H, Near, _, _),
                                   pat_node(P, W, Near, S), scheme(S),
                                   not pattern_hop_held(P, W, H).
% A role stands on files: no frontmatter, no fields, no code to be cited by.
% So it leaves by CITES alone, is never where CITES lands, and takes no
% property or test.
pattern_role_hop(P, W, H) :- pat_hop(P, W, H, Near, _, F),
                             pat_node(P, W, Near, R), role_label(R),
                             F != "CITES".
pattern_role_cited(P, W, H) :- pat_hop(P, W, H, _, Far, "CITES"),
                               pat_node(P, W, Far, R), role_label(R).
pattern_role_prop(P, W, I, F) :- pat_prop(P, W, I, F), pat_node(P, W, I, R),
                                 role_label(R).
% A held field lands on the node the arrow reaches when it can hold that
% scheme's codes. A variant none of whose held fields lands misses; whether a
% miss is refused depends on the far node's other labels (consistency.py).
pattern_hop_lands(P, W, H) :- pat_hop(P, W, H, Near, Far, F),
                              pat_node(P, W, Near, S), ref(S, F),
                              pat_node(P, W, Far, T), ref_target(S, F, T).
pattern_hop_lands(P, W, H) :- pat_hop(P, W, H, Near, _, F),
                              pat_node(P, W, Near, S), ref_target(S, F, "*").
pattern_hop_lands(P, W, H) :- pat_hop(P, W, H, _, _, "CITES").
pattern_hop_lands(P, W, H) :- pat_hop(P, W, H, _, Far, _),
                              pat_node(P, W, Far, T), not scheme(T).
pattern_hop_misses(P, W, H) :- pattern_hop_held(P, W, H),
                               pat_hop(P, W, H, _, Far, _),
                               pat_node(P, W, Far, T), scheme(T),
                               not pattern_hop_lands(P, W, H).
pattern_closure_leaves(P, W, H) :- pat_closure(P, W, H),
                                   pat_hop(P, W, H, Near, Far, _),
                                   pat_node(P, W, Near, S),
                                   pat_node(P, W, Far, T), S != T.
pattern_prop_unheld(P, W, I, F) :- pat_prop(P, W, I, F), pat_node(P, W, I, S),
                                   scheme(S), not nameable(S, F).
pattern_shadows(P, S) :- pattern(P), ref(S, P).
% An outline's facet is shown by some node it names, as a chain's is by its
% scheme.
pattern_facet_held(P, X) :- pat_facet(P, X), pat_shown(P, S), nameable(S, X).
pattern_facet_unheld(P, X) :- pat_facet(P, X), not pattern_facet_held(P, X).

#defined role_label/1.
#show pattern_role_hop/3.
#show pattern_role_cited/3.
#show pattern_role_prop/4.
#show unknown_target/3.
#show converse_missing/3.
#show converse_elsewhere/3.
#show converse_unrequited/3.
#show converse_single/5.
#show derived_unpaired/2.
#show derived_self/2.
#show derived_both/3.
#show invariant_unheld/3.
#show successor_undeclared/2.
#show retires_unknown/2.
#show influence_undeclared/2.
#show citable_unknown/2.
#show citable_active/2.
#show citable_retired/2.
#show chain_unknown/1.
#show facet_unheld/2.
#show walk_undeclared/3.
#show walk_leaves/3.
#show walk_pattern_ends/3.
#show walk_pattern_still/3.
#show output_missing/1.
#show pattern_label_unknown/3.
#show pattern_hop_undeclared/3.
#show pattern_hop_misses/3.
#show pattern_closure_leaves/3.
#show pattern_prop_unheld/4.
#show pattern_shadows/2.
#show pattern_facet_unheld/2.
#show chain_invariant_unheld/2.
