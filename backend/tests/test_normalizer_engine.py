import unittest

from app.models.schemas import FunctionalDependency
from app.services.normalizer_engine import analyze_normal_forms, build_3nf_recommendation


class NormalizerEngineTests(unittest.TestCase):
    def test_partial_dependency_violates_2nf(self):
        forms, _ = analyze_normal_forms(
            ["STUDENT_ID", "COURSE_ID", "STUDENT_NAME"],
            [["STUDENT_ID", "COURSE_ID"]],
            [
                FunctionalDependency(
                    determinant=["STUDENT_ID"],
                    dependent=["STUDENT_NAME"],
                )
            ],
        )

        self.assertEqual(forms[1].status, "violated")

    def test_missing_dependencies_are_not_reported_as_bcnf_pass(self):
        forms, _ = analyze_normal_forms(
            ["ID", "NAME"],
            [["ID"]],
            [],
        )

        self.assertEqual(forms[1].status, "passed")
        self.assertEqual(forms[2].status, "not_assessed")
        self.assertEqual(forms[3].status, "not_assessed")

    def test_dependency_can_establish_a_candidate_key(self):
        forms, _ = analyze_normal_forms(
            ["ID", "NAME"],
            [],
            [FunctionalDependency(determinant=["ID"], dependent=["NAME"])],
        )

        self.assertEqual(forms[2].status, "passed")
        self.assertEqual(forms[3].status, "passed")

    def test_partial_dependency_creates_a_3nf_recommendation(self):
        tables, ddl = build_3nf_recommendation(
            "ENROLLMENT",
            [
                {"name": "STUDENT_ID", "data_type": "NUMBER", "nullable": False},
                {"name": "COURSE_ID", "data_type": "NUMBER", "nullable": False},
                {"name": "STUDENT_NAME", "data_type": "VARCHAR2", "data_length": 100, "char_used": "B", "nullable": True},
            ],
            [["STUDENT_ID", "COURSE_ID"]],
            [
                FunctionalDependency(
                    determinant=["STUDENT_ID"],
                    dependent=["STUDENT_NAME"],
                )
            ],
        )

        self.assertEqual(len(tables), 2)
        self.assertIn("STUDENT_NAME", tables[0].columns)
        self.assertEqual(tables[0].primary_key, ["STUDENT_ID"])
        self.assertIn("CREATE TABLE", ddl)


if __name__ == "__main__":
    unittest.main()
