from analyzer import analyze_request

def test_network_request_routes_to_network_team():
    result = analyze_request(
        "Connection drops at workstation",
        "The ethernet connection disconnects several times during each shift.",
        "Assembly",
        "High",
    )
    assert result["category"] == "Network & Connectivity"
    assert result["assigned_team"] == "Network Operations"
    assert result["priority"] == "High"

def test_missing_details_generate_questions():
    result = analyze_request(
        "Need a new report",
        "Please create a dashboard.",
        "Production planning",
        "Low",
    )
    assert result["category"] in {"Data & Reporting", "Production Application"}
    assert len(result["questions"]) >= 2
