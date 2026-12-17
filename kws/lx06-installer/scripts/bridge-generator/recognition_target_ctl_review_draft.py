"""HOST FIXTURE ONLY: bounded display of the original locked audit result.

The injected callback invokes the existing declaration reviewer in the native
owner's current scope. No matching, pronunciation scoring or save policy here.
Only public issue kinds and ordinal locations leave this per-attempt observer.
"""
import json
from copy import deepcopy

from generated_review_draft import Inspection, OUTPUT_BYTES
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
_KINDS = frozenset('''protected_name protected_wake_overlap pronunciation_unchecked
pronunciation_near dynamic_pronunciation_unchecked pair_analysis_unchecked
duplicate_phrase cross_script_duplicate exact_precedence intersection_unchecked
template_overlap cross_script_template_overlap expression_analysis_unchecked
expression_pair_budget_unchecked expression_witness_budget_unchecked
expression_exact_precedence cross_script_expression_overlap expression_overlap
expression_pronunciation_pairs_unchecked expression_pronunciation_unsupported
expression_pronunciation_unchecked expression_pronunciation_near
expression_dynamic_pronunciation_unchecked expression_pronunciation_budget_unchecked
expression_protected_unsupported expression_protected_match_unchecked
expression_protected_budget_unchecked'''.split())
_FIELDS = frozenset(('official', 'local', 'play', 'ctl_rows', 'exit', 'hangup', 'bargein'))


def _ordinal(value):
    return (type(value) is str and value.isascii() and value.isdecimal()
            and value == str(int(value)) and int(value) < 128)


def _public_report(inspection):
    if (type(inspection) is not Inspection or type(inspection.report) is not bytes
            or len(inspection.report) > OUTPUT_BYTES):
        raise Invalid('target_ctl_review_output')
    source = json.loads(inspection.report)
    if (type(source) is not dict or source.get('status') != 'offline_unverified'
            or source.get('runtime_authorized') is not False
            or type(source.get('saveable')) is not bool or type(source.get('complete')) is not bool
            or type(source.get('issues')) is not list or len(source['issues']) > 8192):
        raise Invalid('target_ctl_review_output')
    issues = []
    for item in source['issues']:
        if (type(item) is not dict or item.get('severity') not in ('error', 'warning', 'pending', 'info')
                or type(item.get('kind')) is not str or type(item.get('locations')) is not list
                or len(item['locations']) > 2):
            raise Invalid('target_ctl_review_output')
        locations = []
        for location in item['locations']:
            if (type(location) is not dict or not _ordinal(location.get('script'))
                    or not (_ordinal(location.get('app')) or location.get('app') == 'channel')
                    or location.get('field') not in _FIELDS):
                raise Invalid('target_ctl_review_output')
            out = {k: location[k] for k in ('script', 'app', 'field')}
            for key in ('row', 'alias', 'branch', 'condition'):
                if key not in location and key in ('branch', 'condition'):
                    continue
                value = location.get(key)
                if type(value) is not int or not 0 <= value <= 2147483646:
                    raise Invalid('target_ctl_review_output')
                out[key] = value
            locations.append(out)
        # Unknown future names are generic hints, never arbitrary owner text.
        issues.append(dict(kind=item['kind'] if item['kind'] in _KINDS else 'review_notice',
                           severity=item['severity'], locations=locations))
    if ((source['saveable'] and any(i['severity'] == 'error' for i in issues))
            or (source['complete'] and any(i['severity'] == 'pending' for i in issues))):
        raise Invalid('target_ctl_review_output')
    result = dict(review_status='observed', audit_saveable=source['saveable'],
                  complete=source['complete'], issues=issues)
    if len(json.dumps(result, separators=(',', ':'), allow_nan=False).encode()) > OUTPUT_BYTES:
        raise Invalid('target_ctl_review_capacity')
    return result


class TargetCtlReviewAudit:
    """Exclusive synchronous borrow; preview and write each need a fresh audit.

    inspect(candidate) returns the existing reviewer's owned Inspection. The
    callback still owns selection/model/session inputs and full save policy.
    A malformed/missing report refuses that attempt; no partial issue list.
    """
    def __init__(self, inspect):
        if not callable(inspect):
            raise Invalid('target_ctl_review_input')
        self.inspect = inspect
        self.active = self.called = False
        self.report = None

    def begin(self):
        if self.active:
            raise Invalid('target_ctl_review_busy')
        self.active, self.called, self.report = True, False, None

    def __call__(self, candidate):
        if not self.active or self.called:
            raise Invalid('target_ctl_review_scope')
        self.called = True
        self.report = _public_report(self.inspect(candidate))
        return self.report['audit_saveable']

    def projection(self):
        return deepcopy(self.report) if self.report is not None else dict(
            review_status='unavailable', complete=False, issues=[])

    def end(self):
        self.active, self.called, self.report = False, False, None
