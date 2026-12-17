"""Host-only static branch name positives, including unselected OR branches."""
import ctypes as C

from protected_expression_review_draft import ProtectedExpressionReviewOwner
from settings_draft import Invalid, bounded

LX06_TEST_FIXTURE_ONLY = True


class _StaticHits(C.Structure):
    _fields_ = [('matched', C.c_uint64), ('inspected', C.c_uint64), ('branches', C.c_uint)]


class StaticBranchReviewOwner(ProtectedExpressionReviewOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.gpb_static.argtypes = [C.c_char_p, C.c_char_p, C.c_uint, C.POINTER(_StaticHits)]
        self.lib.gpb_hits_size.restype = C.c_size_t
        if self.lib.gpb_hits_size() != C.sizeof(_StaticHits):
            raise Invalid('analysis_static_owner')

    def static_names(self, phrase, word, budget=1000000):
        if type(budget) is not int or not 1 <= budget <= 1000000:
            raise Invalid('analysis_protected_match_budget')
        bounded(phrase, 'phrase')
        bounded(word, 'wake_phrase')
        out = _StaticHits()
        rc = self.lib.gpb_static(phrase.encode('utf-8'), word.encode('utf-8'), budget, C.byref(out))
        if rc in (-2, -3):
            return None
        if rc:
            raise Invalid('analysis_static_expression')
        if (not 1 <= out.branches <= 64 or out.inspected >> out.branches
                or out.matched & ~out.inspected):
            raise Invalid('analysis_static_owner')
        return tuple(b for b in range(out.branches) if out.matched & (1 << b))

    def protected_names(self, phrase, word, budget):
        positives, unchecked = super().protected_names(phrase, word, budget)
        branches = self.static_names(phrase, word, budget)
        if branches is None:
            return positives, True
        # Preserve the selected-branch classification. Add each other static
        # positive once; dynamic selected branches do not mask these errors.
        already = {b for b, variables, _ in positives if not variables}
        extra = tuple((b, 0, 'native_static_branch') for b in branches if b not in already)
        return positives + extra, unchecked
