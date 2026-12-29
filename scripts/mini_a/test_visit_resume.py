"""Synthetic regression cases for Image Plane. No local records."""
import unittest
from test_lesson_replay import example
from roof_eval import freeze_lesson


def prepared():
    packet = example()
    for row in packet['inventory'][:3]:
        row['identity'].update(source='image_plane', allocation='a'+row['case_id'],
                               billable_event=row['event'], same_site_review='sister-review',
                               ladder_trace='r'+row['case_id'])
    return packet


class Admission(unittest.TestCase):
    def test_two_visits_one_roof(self):
        p = prepared()
        a,b = p['inventory'][1:3]
        b['identity']['site'] = b['site_id'] = a['site_id']
        with self.assertRaisesRegex(ValueError, 'distinct development sites'):
            freeze_lesson(p)

    def test_export_is_not_local_identity(self):
        p = prepared()
        p['inventory'][1]['identity']['source'] = 'visual_observations'
        with self.assertRaisesRegex(ValueError, 'local Image Plane'):
            freeze_lesson(p)

    def test_no_portal_link_needed(self):
        self.assertTrue(freeze_lesson(prepared()))

    def test_wrong_event(self):
        p = prepared()
        p['inventory'][0]['identity']['billable_event'] = 'other'
        with self.assertRaisesRegex(ValueError, 'local Image Plane'):
            freeze_lesson(p)
