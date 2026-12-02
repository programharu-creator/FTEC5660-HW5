"""Offline checks for learning, rollback, budgets and arithmetic. Author: eula."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import hw5


class FakeModel:
    def __init__(self, replies=(), initial_calls=0):
        self.replies = iter(replies)
        self.count = initial_calls
        self.limit = 1500
        self.messages = []

    def calls(self):
        return self.count

    def invoke(self, messages, **kwargs):
        self.count += 1
        self.messages.append(messages)
        return SimpleNamespace(content=next(self.replies, ''))


def instruction(label):
    return 'Apply the general rule learned from numeric feedback. ' + label


def rows():
    forms = ['What was the change in Revenue from 2018 to 2019?',
             'What was the growth in Revenue from 2017 to 2019?',
             'How did Cash as a share of Assets change from 2018 to 2019?',
             'By how much did Costs increase from 2018 to 2019?',
             'What was the average Revenue over 2018 and 2019?',
             'What was the ratio of Cash to Assets in 2019?']
    return [dict(id=f'L{i}', question=q, report='TABLE\n2018 | 2019\n100 | 120',
                 model_answer=1, correct_answer=20, correct=0) for i,q in enumerate(forms)]


class HomeworkTests(unittest.TestCase):
    def test_formula_preserves_precision(self):
        m=FakeModel([json.dumps({'formula':'(120-100)/100*100/3','answer':6.7})])
        actual=hw5.answer(m,'General instructions',dict(report='table',question='question'))
        self.assertAlmostEqual(actual,20/3)
        self.assertEqual(m.calls(),1)

    def test_math_notation_is_normalized(self):
        self.assertAlmostEqual(hw5._calculate('((121/100)^(1/2)-1)*100'),10.0)
        self.assertEqual(hw5._calculate('12\u22125'),7)
        self.assertEqual(hw5._calculate('6\u00d72'),12)

    def test_numeric_fallback_and_invalid_output(self):
        for reply,expected in [('{}',None),('unreadable',None),
                               ('{"formula":"1/0","answer":12.34567}',12.34567),
                               ('{"answer":"inf"}',None)]:
            with self.subTest(reply=reply):
                self.assertEqual(hw5.answer(FakeModel([reply]),'Rules',
                                 dict(report='table',question='question')),expected)

    def test_target_is_hidden_during_answering(self):
        m=FakeModel(['{"formula":"100+20","answer":120}'])
        item=dict(id='Lx',report='Revenue 100 and 20',question='What is the sum?',answer=987654321)
        accuracy,_=hw5.score(m,'Rules',[item])
        self.assertEqual(accuracy,0)
        self.assertNotIn('987654321',str(m.messages))

    def run_loop(self, scores, labels, max_rounds=5, start=0):
        m=FakeModel([json.dumps({'instructions':instruction(x)}) for x in labels],start)
        learn=rows()
        check=[dict(id=f'C{i}',question='CHECK_ONLY_SENTINEL',report='private check table',answer=999) for i in range(100)]
        learning_evaluations=[]
        def evaluate(model, rules, items):
            model.count += len(items)
            if items is learn:
                learning_evaluations.append(rules)
                return 10.0,rows()
            label=next((x for x in labels if rules==instruction(x)),'initial')
            return scores[label],[]
        proposals=iter(labels)
        def propose(model,current,learning,rules,number):
            label=next(proposals)
            model.count += 1
            return instruction(label),{'change':instruction(label)},learning
        with patch.object(hw5,'score',side_effect=evaluate), patch.object(hw5,'_propose_rules',side_effect=propose), patch('builtins.open',side_effect=AssertionError('File access')):
            best,history=hw5.improve(m,m,learn,check,max_rounds)
        return m,best,history,learning_evaluations

    def test_rejected_rewrites_preserve_best_and_learning_cache(self):
        m,best,history,evaluations=self.run_loop(
            {'initial':50,'good':70,'bad':40,'weaker':60},['good','bad','weaker'])
        self.assertEqual(best,instruction('good'))
        self.assertEqual([h['kept'] for h in history],[True,True,False,False])
        self.assertEqual([h['best_check_score'] for h in history],[50,70,70,70])
        self.assertEqual(len(evaluations),2)
        self.assertNotIn('CHECK_ONLY_SENTINEL',str(m.messages))

    def test_round_cap_is_five(self):
        labels=[f'candidate{i}' for i in range(1,7)]
        scores={'initial':50,**{x:50+2*i for i,x in enumerate(labels,1)}}
        m,best,history,_=self.run_loop(scores,labels,max_rounds=99)
        self.assertEqual(len(history),6)
        self.assertEqual(best,instruction('candidate5'))
        self.assertLess(m.calls(),1500)

    def test_budget_reserves_complete_round(self):
        m,best,history,_=self.run_loop({'initial':50},[],start=1300)
        self.assertEqual(m.calls(),1400)
        self.assertEqual(len(history),1)
        self.assertEqual(best,hw5.INITIAL_INSTRUCTIONS)

    def test_final_point_to_perfect_is_kept(self):
        _,best,history,_=self.run_loop({'initial':99,'perfect':100},['perfect'])
        self.assertEqual(best,instruction('perfect'))
        self.assertEqual(len(history),2)

    def test_small_gain_is_rejected(self):
        _,best,history,_=self.run_loop({'initial':80,'one':81,'two':81},['one','two'])
        self.assertEqual(best,hw5.INITIAL_INSTRUCTIONS)
        self.assertFalse(history[1]['kept'])

    def test_numeric_evidence_rejects_inconsistent_rule(self):
        examples=[dict(id='one',correct_answer=20),dict(id='two',correct_answer=25)]
        reply=json.dumps({'rule':'Compute a percentage using the earlier value as denominator.',
                          'checks':[{'id':'one','expression':'(120-100)/100*100'},
                                    {'id':'two','expression':'(250-200)'}]})
        rule,feedback=hw5._rule_feedback(reply,examples)
        self.assertEqual(rule,'')
        self.assertIn('two',feedback)

    def test_numeric_evidence_accepts_matching_demonstrations(self):
        examples=[dict(id='one',correct_answer=20),dict(id='two',correct_answer=25)]
        reply=json.dumps({'rule':'Compute a percentage using the earlier value as denominator.',
                          'checks':[{'id':'one','expression':'(120-100)/100*100'},
                                    {'id':'two','expression':'(250-200)/200*100'}]})
        rule,feedback=hw5._rule_feedback(reply,examples)
        self.assertTrue(rule)
        self.assertFalse(feedback)

    def test_error_selection_covers_question_forms(self):
        selected=hw5._diverse_rows(rows()*5,6,1)
        self.assertEqual(len({hw5.question_kind(r['question']) for r in selected}),6)


if __name__=='__main__':
    unittest.main()
