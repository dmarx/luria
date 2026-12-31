% luria/logic/coverage.lp
% facts: documents values
% Coverage rules (`coverage:` in luria.yaml, ADR-183): every value of a
% vocabulary is named in a field by some document of a scheme.
%
% Each rule arrives as facts beside this program, generated from the config
% (`luria/coverage.py`):
%
%   coverage_term(R, V, D)      a value V of the rule's vocabulary, and the
%                               document D that is its term ("" when the
%                               vocabulary is declared rather than sourced)
%   coverage_where(R, W)        D must be at status W (none: any status)
%   coverage_by(R, S, F)        a document of scheme S names V in field F…
%   coverage_by_status(R, W)    …at status W (none: any status)
%
% `uncovered(R, V, D)`: a value the rule asks for and no document names.
% One negation, over atoms derived from ground facts: stratified, one
% answer set.

gated_where(R) :- coverage_where(R, _).
gated_by(R) :- coverage_by_status(R, _).

eligible(R, V, D) :- coverage_term(R, V, D), not gated_where(R).
eligible(R, V, D) :- coverage_term(R, V, D), coverage_where(R, W),
                     status(D, W).

naming(R, E, V) :- coverage_by(R, S, F), coverage_term(R, V, _),
                   value(E, F, _, V), doc(E, S).

covered(R, V) :- naming(R, _, V), not gated_by(R).
covered(R, V) :- naming(R, E, V), status(E, W), coverage_by_status(R, W).

uncovered(R, V, D) :- eligible(R, V, D), not covered(R, V).

#show uncovered/3.
