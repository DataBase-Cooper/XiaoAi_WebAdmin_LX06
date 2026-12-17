"""LX06_TEST_FIXTURE_ONLY: A-owned, consistent native catalog lease provider.

No filesystem/JSON declaration parser, lock service, caps validator or clock.
The session owns the ORIGINAL settings lock; other owners retain their leases
for modes/local wakes/caps until native commit finishes. Not a registered API.
"""
from copy import deepcopy

from settings_draft import Invalid
from owner_transaction_draft import candidate_views

LX06_TEST_FIXTURE_ONLY = True


class CatalogReviewProvider:
    """acquire_external() -> private data/current()/release() owner lease.

    data contains modes_by_script, local_wakes, caps, source. Per-script modes
    are explicit session-owner facts, never inferred from App/op/audio names.
    Native enumeration supplies ALL other views from current uploaded bytes
    and original settings records. No old UI/caller other_views are accepted.
    """
    def __init__(self, native, k4, acquire_external):
        if not callable(acquire_external):
            raise Invalid("catalog_owner")
        self.native, self.k4, self.acquire_external = native, k4, acquire_external
        self.busy = False
        self.cleanup_failed = False

    def __call__(self):
        if self.busy or self.cleanup_failed:
            raise Invalid("catalog_owner_unavailable")
        self.busy = True
        external = catalog = None
        try:
            external = self.acquire_external()
            if external is None or not callable(getattr(external, "release", None)):
                raise Invalid("catalog_owner_lease")
            if external.current() is not True:
                raise Invalid("catalog_owner_changed")
            catalog = self.native.acquire_catalog()
            data = deepcopy(external.data)
            if (not isinstance(data, dict) or set(data) !=
                    {"modes_by_script", "local_wakes", "caps", "source"} or
                    not isinstance(data["modes_by_script"], dict)):
                raise Invalid("catalog_owner_data")
            target = self.native.name.decode("ascii")
            if target not in data["modes_by_script"]:
                raise Invalid("session_owner_missing")
            views = []
            for name, public in catalog.public_views():
                modes = data["modes_by_script"].get(name, {})
                views.extend(candidate_views(public, name, self.k4, modes))
            snapshot = dict(modes=data["modes_by_script"][target], other_views=views,
                            **{key: data[key] for key in ("local_wakes", "caps", "source")})
            lease = _CatalogLease(self, catalog, external, snapshot)
            if not lease.current():
                raise Invalid("catalog_owner_changed")
            return lease
        except BaseException:
            # Acquisition has not transferred ownership to ReviewedTransaction.
            # Unwind in reverse order while the original native lock is held.
            try:
                if external is not None:
                    external.release()
            except BaseException:
                self.cleanup_failed = True
            finally:
                if catalog is not None:
                    catalog.release()
                self.busy = False
            raise Invalid("catalog_acquire_refused") from None


class _CatalogLease:
    def __init__(self, provider, catalog, external, data):
        self.provider, self.catalog, self.external, self.data = provider, catalog, external, data
        self.live = True

    def current(self):
        return self.live and self.external.current() is True and self.catalog.current()

    def release(self):
        if not self.live:
            return
        self.live = False
        self.data = None
        try:
            # The borrowed settings lock is still held while other owners exit.
            self.external.release()
        except BaseException:
            self.provider.cleanup_failed = True
            raise Invalid("catalog_release_failed") from None
        finally:
            self.catalog.release()
            self.provider.busy = False
