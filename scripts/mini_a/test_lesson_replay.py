"""Isolated visit evidence. No customer data or actual model output."""
import unittest
import roof_eval


def example():
    inventory = []
    for i, split in enumerate(['teach','dev','dev','sealed']):
        inventory.append(dict(case_id=str(i), split=split, site_id='site'+str(i),
                              photo_hashes=['photo'+str(i)], sequence_ids=['seq'+str(i)],
                              reference_version='key1'))
    for row in inventory[:3]:
        i = row['case_id']
        row.update(event='visit'+i, identity=dict(source='image_plane', allocation='alloc'+i,
                   billable_event='visit'+i, same_site_review='links'+i,
                   ladder_trace='trace'+i, receipt='id'+i, site=row['site_id'],
                   decision='confirmed', confidence='high', authority='clear',
                   lanes=['lane1_job_ref','lane3_project_folders']),
                   duty=dict(receipt='duty'+i, event='visit'+i, open=['report'],
                             superseded=[], coverage='complete'))
    lesson=dict(id='L1', source='0', status='approved', approval='approval1',
                draft='From the estimate, irrigation is installed.',
                final='Irrigation was offered. Check installation separately.',
                before_photos=['proposal'], after_photos=['visit'],
                principle='Distinguish an offer from completed work. Use dated evidence.')
    cases=[]
    for i,role in [('1','transfer'),('2','counterexample')]:
        expected=dict(photo_type='outlet', observation='outlet visible',
                      diagnosis='cause unknown', intervention='inspect',
                      commercial_scope='inspection only', uncertainty='cause unconfirmed',
                      installation='unknown' if i=='1' else 'confirmed',
                      open=['report'], outcome='unverified')
        before=dict(expected)
        if i=='1':
            before.update(installation='confirmed',intervention='replace')
        cases.append(dict(case_id=i, role=role, key=expected,
                          evidence=['estimate','paid_visit'] if i=='1' else ['installation_record','paid_visit'],
                          before=dict(answer=before, lessons=[]),
                          after=dict(answer=dict(expected), lessons=['L1'])))
    return dict(inventory=inventory, lesson=lesson, cases=cases)


class Replay(unittest.TestCase):
    def setUp(self):
        self.p=example()

    def test_hold_identity(self):
        self.p['inventory'][1]['identity']['decision']='ambiguous'
        with self.assertRaisesRegex(ValueError,'identity'):
            getattr(roof_eval,'freeze_lesson',lambda p:roof_eval.freeze(p['inventory']))(self.p)

    def test_duplicate_lane(self):
        self.p['inventory'][1]['identity']['lanes']=['lane1_job_ref']*2
        with self.assertRaisesRegex(ValueError,'corroboration'):
            roof_eval.freeze_lesson(self.p)

    def test_paired_delta(self):
        r=roof_eval.replay(self.p,roof_eval.freeze_lesson(self.p))
        self.assertEqual(r['before_errors'],{'1':['installation','intervention'],'2':[]})
        self.assertEqual(r['after_errors'],{'1':[],'2':[]})
        self.assertTrue(r['bounded_improvement'])

    def test_wrong_generalisation(self):
        self.p['cases'][1]['after']['answer']['installation']='unknown'
        r=roof_eval.replay(self.p,roof_eval.freeze_lesson(self.p))
        self.assertFalse(r['bounded_improvement'])
        self.assertEqual(r['after_errors']['2'],['installation'])

    def test_paid_visit(self):
        self.p['cases'][0]['after']['answer']['open']=[]
        r=roof_eval.replay(self.p,roof_eval.freeze_lesson(self.p))
        self.assertIn('open',r['after_errors']['1'])
        self.assertFalse(r['bounded_improvement'])

    def test_changed_key(self):
        digest=roof_eval.freeze_lesson(self.p)
        self.p['cases'][1]['key']['intervention']='monitor'
        with self.assertRaisesRegex(ValueError,'changed'):
            roof_eval.replay(self.p,digest)

    def test_not_consumed(self):
        self.p['cases'][1]['after']['lessons']=[]
        with self.assertRaisesRegex(ValueError,'exposure'):
            roof_eval.replay(self.p,roof_eval.freeze_lesson(self.p))

    def test_not_approved(self):
        self.p['lesson']['status']='pending'
        with self.assertRaisesRegex(ValueError,'approval'):
            roof_eval.freeze_lesson(self.p)

    def test_sealed(self):
        self.p['cases'][1]['case_id']='3'
        with self.assertRaisesRegex(ValueError,'development'):
            roof_eval.freeze_lesson(self.p)

    def test_invalid_lane(self):
        self.p['inventory'][1]['identity']['lanes'][1]='made_up'
        with self.assertRaisesRegex(ValueError,'unknown lane'):
            roof_eval.freeze_lesson(self.p)

    def test_same_event(self):
        self.p['inventory'][2]['event']='visit1'
        with self.assertRaisesRegex(ValueError,'repeated event'):
            roof_eval.freeze_lesson(self.p)

    def test_settled(self):
        identity=self.p['inventory'][1]['identity']
        identity.update(authority='settled',lanes=['lane0_settled_answer'],ruling='decision1')
        self.assertTrue(roof_eval.freeze_lesson(self.p))
        del identity['ruling']
        with self.assertRaisesRegex(ValueError,'settled ruling'):
            roof_eval.freeze_lesson(self.p)

    def test_missing_duty_coverage(self):
        self.p['inventory'][2]['duty']['coverage']='partial'
        with self.assertRaisesRegex(ValueError,'hold duty'):
            roof_eval.freeze_lesson(self.p)

    def test_wrong_scope(self):
        self.p['cases'][0]['after']['answer']['commercial_scope']='full replacement'
        r=roof_eval.replay(self.p,roof_eval.freeze_lesson(self.p))
        self.assertEqual(r['after_errors']['1'],['commercial_scope'])
        self.assertFalse(r['bounded_improvement'])
