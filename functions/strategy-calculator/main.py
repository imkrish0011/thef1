"""Zoho Catalyst Serverless Function: Standalone Fast Strategy Window Calculator."""
import json

CIRCUIT_PITS = {
    "bahrain": {"total_laps": 57, "pit_loss_green": 24.2, "pit_loss_sc": 14.5},
    "silverstone": {"total_laps": 52, "pit_loss_green": 21.8, "pit_loss_sc": 13.0},
    "monza": {"total_laps": 53, "pit_loss_green": 24.5, "pit_loss_sc": 14.5},
    "monaco": {"total_laps": 78, "pit_loss_green": 22.0, "pit_loss_sc": 13.5}
}

def handler(context, basicIO):
    """Catalyst AdvancedIO Function Entrypoint."""
    try:
        req_body = basicIO.get_request_body()
        data = json.loads(req_body) if isinstance(req_body, str) else (req_body or {})
        
        circuit_id = data.get("circuit_id", "bahrain").lower()
        start_compound = data.get("start_compound", "MEDIUM").upper()
        
        circ = CIRCUIT_PITS.get(circuit_id, CIRCUIT_PITS["bahrain"])
        total_laps = circ["total_laps"]

        # 1-Stop Window estimation
        pit_start = int(total_laps * 0.35)
        pit_end = int(total_laps * 0.45)

        response_payload = {
            "status": "success",
            "circuit_id": circuit_id,
            "total_laps": total_laps,
            "start_compound": start_compound,
            "recommended_strategy": f"1-Stop: {start_compound} ➔ HARD",
            "optimal_pit_window": [pit_start, pit_end],
            "estimated_green_loss_s": circ["pit_loss_green"],
            "estimated_sc_loss_s": circ["pit_loss_sc"]
        }

        basicIO.write(json.dumps(response_payload))
        basicIO.set_status(200)
    except Exception as e:
        basicIO.write(json.dumps({"status": "error", "message": str(e)}))
        basicIO.set_status(500)
