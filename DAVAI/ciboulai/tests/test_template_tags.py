import json

from template_tags.custom_tags import leadExpertItselfValue


class TestLeadExpertItselfValue:
    def test_returns_value_for_lead_expert(self):
        doc = {
            'continuity': {'leadExpert': 'myexpert'},
            'itself': {'myexpert': {'metric': 1.5}},
        }
        result = leadExpertItselfValue(json.dumps(doc))
        assert 'metric' in result and '1.5' in result

    def test_missing_lead_expert_in_itself_returns_none(self):
        doc = {
            'continuity': {'leadExpert': 'ghost'},
            'itself': {'other': {'metric': 1.5}},
        }
        assert leadExpertItselfValue(json.dumps(doc)) is None

    def test_missing_continuity_returns_none(self):
        assert leadExpertItselfValue(json.dumps({'itself': {}})) is None
