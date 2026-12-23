"""B0: the eight navigation areas as a view over the registry. It renders nothing in production."""
import copy
import unittest

from builder import areas

PAGES = areas.registry_pages()
MAP = areas.load(areas.FIXTURE)


class Areas(unittest.TestCase):
    def test_every_identity_has_one_area(self):
        self.assertEqual(areas.problems(PAGES, MAP), [])
        view = areas.project(PAGES, MAP)
        self.assertEqual(list(view), list(areas.AREAS) + [areas.COMPANION])
        listed = [i for rows in view.values() for i in rows]
        self.assertEqual(sorted(listed), sorted(p["id"] for p in PAGES if not p.get("archived")))
        self.assertEqual({a: len(v) for a, v in view.items()},
                         {"library": 22, "tools": 1, "workspace": 2, "ai": 1, "finance": 1,
                          "fitness": 1, "music": 1, "games": 1, "radio": 1})
        self.assertEqual(view["radio"], ["mellowmuffle-radio"])

    def test_identities_and_paths_stay_as_reviewed(self):
        reviewed = areas.load(areas.FIXTURE.parent / "phase0.json")
        self.assertEqual({p["id"]: areas.path(p) for p in PAGES},
                         {i: row[0] for i, row in reviewed.items()})

    def broken(self, change):
        pages, table = copy.deepcopy(PAGES), copy.deepcopy(MAP)
        change(pages, table)
        return areas.problems(pages, table)

    def test_bad_input_fails(self):
        cases = {
            "no area": lambda p, m: m["primary"].pop("done-depot"),
            "unknown id": lambda p, m: m["primary"].update({"ghost": "tools"}),
            "unknown area": lambda p, m: m["primary"].update({"done-depot": "misc"}),
            "cross-list repeats primary": lambda p, m: m["also"].update({"done-depot": ["workspace"]}),
            "cross-list twice": lambda p, m: m["also"].update({"done-depot": ["ai", "ai"]}),
            "duplicate id": lambda p, m: p.append(dict(p[0], slug="other")),
            "duplicate path": lambda p, m: p[1].update(kind=p[0]["kind"], slug=p[0]["slug"]),
            "alias takes a live path": lambda p, m: p[1].update(aliases=[areas.path(p[0])]),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.broken(change), [])
        with self.assertRaises(ValueError):
            areas.project(PAGES, {"primary": {}, "also": {}})

    def test_a_repeated_key_in_the_file_fails(self):
        with self.assertRaises(ValueError):
            areas.parse('{"primary":{"a":"tools","a":"ai"},"also":{}}')


if __name__ == "__main__":
    unittest.main()
