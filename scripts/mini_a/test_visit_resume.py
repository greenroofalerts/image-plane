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


class Resume(unittest.TestCase):
    def test_order(self):
        from visit_resume import resume, FIRST, DUTY, EDIT
        p = prepared()
        row = p['inventory'][0]
        del p['lesson']
        row['identity']['decision'] = 'ambiguous'
        row['duty']['coverage'] = 'partial'
        self.assertEqual(resume(), ('HOLD', FIRST))
        self.assertEqual(resume(p), ('HOLD', FIRST))
        row['identity']['decision'] = 'confirmed'
        self.assertEqual(resume(p), ('HOLD', DUTY))
        row['duty']['coverage'] = 'complete'
        self.assertEqual(resume(p), ('HOLD', EDIT))

    def test_resume_after_freeze(self):
        from visit_resume import resume
        p = prepared()
        self.assertEqual(resume(p)[0], 'HOLD')
        for c in p['cases']:
            del c['before'], c['after']
        state, action = resume(p)
        self.assertEqual(state, 'FREEZE')
        digest = action.split()[-1]
        self.assertEqual(resume(p,digest)[0], 'HOLD')
        self.assertEqual(resume(prepared(),'wrong')[0], 'HOLD')
        self.assertIn('Paired gain only', resume(prepared(),digest)[1])
        p = prepared()
        p['cases'][0]['after']['answer']['open'] = []
        self.assertIn('No bounded gain',resume(p,digest)[1])
