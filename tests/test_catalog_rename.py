import unittest

from boiler_reviews.catalog.impact import compare_catalogs, revalidate_saved_plan
from boiler_reviews.catalog.schema import CatalogDocument


class CatalogRenameTests(unittest.TestCase):
    def test_existing_plan_sees_change_even_when_course_code_is_renamed(self):
        def catalog(version, code):
            return CatalogDocument.model_validate({
                "institution_code": "XX", "institution_name": "X", "version": version,
                "courses": [{"code": code, "stable_code": "STABLE42", "title": "Course", "credits": 3}],
            })
        impact = compare_catalogs(catalog("1", "CS101"), catalog("2", "CS201"),
                                  saved_plan_courses={"old": ("CS101",), "stable": ("STABLE42",),
                                                      "new": ("CS201",), "other": ("CS301",)})
        for plan, selected in (("old", "CS101"), ("stable", "STABLE42"), ("new", "CS201")):
            with self.subTest(plan=plan):
                result = revalidate_saved_plan(impact, plan, {selected})
                self.assertEqual(result["status"], "needs_review")
                self.assertEqual(result["affected_selected_courses"], [selected])
        self.assertEqual(revalidate_saved_plan(impact, "other", {"CS301"})["status"], "unchanged")
