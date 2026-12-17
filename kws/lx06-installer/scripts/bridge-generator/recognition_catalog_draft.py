"""LX06_TEST_FIXTURE_ONLY: same writer plus the anchored flat peer catalog.

This catalog is not web88's persistent/temporary/.appmeta catalog. No model
connector, settings placement, permission or product entry is provided here.
"""
from recognition_transaction_draft import NativeRecognitionTransaction
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class NativeRecognitionCatalogTransaction(NativeRecognitionTransaction):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self._native_edit = self.lib.rec_catalog_apply_loaded
            self._native_edit.argtypes = self.lib.rec_owner_apply_loaded.argtypes
        except BaseException:
            self.close()
            raise Invalid('recognition_catalog_unavailable') from None
