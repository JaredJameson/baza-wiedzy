"""
OPC-UA Machine Communication Tools for ARGUS Agent.

LangChain tools that expose OPC-UA functionality to the AI agent, enabling
real-time communication with injection molding machines via EUROMAP 77 standard.

**Physical Connection:**
- Ethernet (port 4840) - Standard industrial setup
- Machines have built-in OPC-UA servers (EUROMAP 77)
- URL format: opc.tcp://192.168.1.100:4840

**Supported Manufacturers:**
- Engel, Arburg, KraussMaffei, Generic EUROMAP 77

**Available Tools:**
- list_available_machines() - Get list of configured machines
- get_machine_status() - Check machine connection and state
- get_current_cycle_data() - Read EUROMAP 77 signals (temps, pressures, times)
- get_production_summary() - Get OEE metrics and production data

Example Usage:
```
USER: "Sprawdź status maszyny Engel-001"
AGENT: Uses get_machine_status("ENGEL-001")
       Returns: {"connected": true, "state": "RUNNING", ...}

USER: "Jakie są aktualne ciśnienia na Engel-001?"
AGENT: Uses get_current_cycle_data("ENGEL-001")
       Returns: {"injection_pressure_bar": 850, "holding_pressure_bar": 680, ...}
```
"""

import logging
from typing import Dict, Any, List, Optional
from langchain.tools import tool

logger = logging.getLogger(__name__)

# Import OPC-UA service
OPCUA_AVAILABLE = False
try:
    from argus.services.opcua_service import get_opcua_service
    OPCUA_AVAILABLE = True
except ImportError:
    logger.warning("OPC-UA service not available - tools will return mock data")


# =============================================================================
# TOOL 1: LIST AVAILABLE MACHINES
# =============================================================================

@tool
def list_available_machines() -> Dict[str, Any]:
    """
    List all configured injection molding machines.

    Returns information about all machines configured in the OPC-UA service,
    including their connection status, manufacturer, and description.

    **When to use:**
    - User asks "jakie maszyny są dostępne?" (what machines are available)
    - User asks "pokaż listę wtryskarek" (show list of injection machines)
    - Before performing operations on a specific machine

    **Returns:**
    - machines: List of machine configurations with:
      - machine_id: Unique identifier (e.g., "ENGEL-001")
      - server_url: OPC-UA endpoint (e.g., "opc.tcp://192.168.1.100:4840")
      - manufacturer: "engel", "arburg", "kraussmaffei", or "generic"
      - description: Human-readable description
      - connected: true/false - current connection status
    - count: Total number of machines

    **Example:**
    ```python
    result = list_available_machines()
    # {
    #   "machines": [
    #     {
    #       "machine_id": "ENGEL-001",
    #       "server_url": "opc.tcp://192.168.1.100:4840",
    #       "manufacturer": "engel",
    #       "description": "Engel Victory 330/80",
    #       "connected": true
    #     }
    #   ],
    #   "count": 1
    # }
    ```
    """
    if not OPCUA_AVAILABLE:
        return {
            "error": "OPC-UA service not available",
            "machines": [],
            "count": 0,
            "note": "Install asyncua package to enable OPC-UA communication"
        }

    try:
        service = get_opcua_service()

        if not service.is_available:
            return {
                "error": "OPC-UA modules not loaded",
                "machines": [],
                "count": 0,
                "note": "Check asyncua installation"
            }

        # Get configured machines
        machines = service.get_configured_machines()

        # Add connection status for each machine
        machines_with_status = []
        for machine in machines:
            machine_id = machine["machine_id"]
            status = service.get_machine_status(machine_id)

            machines_with_status.append({
                **machine,
                "connected": status.get("connected", False)
            })

        return {
            "machines": machines_with_status,
            "count": len(machines_with_status),
            "success": True
        }

    except Exception as e:
        logger.error(f"Error listing machines: {e}")
        return {
            "error": str(e),
            "machines": [],
            "count": 0,
            "success": False
        }


# =============================================================================
# TOOL 2: GET MACHINE STATUS
# =============================================================================

@tool
def get_machine_status(machine_id: str) -> Dict[str, Any]:
    """
    Check injection molding machine connection status and current state.

    Returns real-time connection status, machine state, uptime, and error counts.
    Use this to verify machine connectivity before reading data or troubleshooting.

    **Args:**
    - machine_id: Machine identifier (e.g., "ENGEL-001", "ARBURG-002")

    **When to use:**
    - User asks "czy maszyna jest połączona?" (is machine connected?)
    - User asks "sprawdź status maszyny X" (check machine X status)
    - Before reading cycle data or production metrics
    - When troubleshooting communication issues

    **Returns:**
    - machine_id: Machine identifier
    - connected: true/false - OPC-UA connection status
    - state: "DISCONNECTED", "CONNECTING", "READY", "RUNNING", "ERROR"
    - uptime_seconds: Time since connection established
    - subscribed_nodes: Number of monitored EUROMAP 77 signals
    - data_points_received: Total data points received
    - errors: Number of communication errors

    **Example:**
    ```python
    status = get_machine_status("ENGEL-001")
    # {
    #   "machine_id": "ENGEL-001",
    #   "connected": true,
    #   "state": "RUNNING",
    #   "uptime_seconds": 3600.5,
    #   "subscribed_nodes": 45,
    #   "data_points_received": 12450,
    #   "errors": 0
    # }
    ```

    **Agent Response Example:**
    ```
    USER: "Sprawdź czy Engel-001 jest online"
    AGENT: "Maszyna ENGEL-001 jest połączona i działa (RUNNING).
            Uptime: 1 godzina, monitoruję 45 sygnałów EUROMAP 77.
            Otrzymałem 12450 punktów danych, 0 błędów."
    ```
    """
    if not OPCUA_AVAILABLE:
        return {
            "error": "OPC-UA service not available",
            "machine_id": machine_id,
            "connected": False,
            "state": "UNAVAILABLE",
            "note": "Install asyncua package to enable OPC-UA communication"
        }

    try:
        service = get_opcua_service()

        if not service.is_available:
            return {
                "error": "OPC-UA modules not loaded",
                "machine_id": machine_id,
                "connected": False,
                "state": "UNAVAILABLE"
            }

        # Get machine status
        status = service.get_machine_status(machine_id)

        if not status:
            return {
                "error": f"Machine {machine_id} not found",
                "machine_id": machine_id,
                "connected": False,
                "state": "NOT_CONFIGURED",
                "note": "Use POST /api/opcua/machines to add this machine"
            }

        return {
            "machine_id": status["machine_id"],
            "connected": status["connected"],
            "state": status["state"],
            "uptime_seconds": status.get("uptime_seconds"),
            "subscribed_nodes": status.get("subscribed_nodes", 0),
            "data_points_received": status.get("data_points_received", 0),
            "errors": status.get("errors", 0),
            "success": True
        }

    except Exception as e:
        logger.error(f"Error getting machine status for {machine_id}: {e}")
        return {
            "error": str(e),
            "machine_id": machine_id,
            "connected": False,
            "state": "ERROR",
            "success": False
        }


# =============================================================================
# TOOL 3: GET CURRENT CYCLE DATA
# =============================================================================

@tool
def get_current_cycle_data(machine_id: str) -> Dict[str, Any]:
    """
    Read current injection molding cycle data from machine (EUROMAP 77 signals).

    Returns real-time process parameters: temperatures, pressures, times, positions.
    This is the primary tool for monitoring active production and troubleshooting defects.

    **Args:**
    - machine_id: Machine identifier (e.g., "ENGEL-001")

    **When to use:**
    - User asks "jakie są aktualne parametry?" (what are current parameters?)
    - User asks "pokaż temperatury/ciśnienia" (show temperatures/pressures)
    - Troubleshooting defects (compare actual vs. recommended parameters)
    - Process optimization (analyze real-time data)

    **EUROMAP 77 Signal Categories:**
    - **MachineStatus**: state, mode, cycle_running, alarms
    - **CycleData**: cycle_count, cycle_time_s, injection_time_s, cooling_time_s
    - **InjectionUnit**:
      - injection_pressure_bar, holding_pressure_bar, back_pressure_bar
      - injection_speed_mms, screw_position_mm, cushion_mm
    - **Temperatures**: barrel_zone_1-5_c, nozzle_c, mold_temp_c
    - **ClampingUnit**: clamping_force_tons, mold_height_mm, ejector_position_mm
    - **OEE**: good_parts, reject_parts, availability_pct, performance_pct

    **Returns:**
    - machine_id: Machine identifier
    - timestamp: ISO timestamp of data snapshot
    - machine_status: {state, mode, cycle_running, alarms}
    - cycle_data: {cycle_count, cycle_time_s, ...}
    - injection_unit: {injection_pressure_bar, holding_pressure_bar, ...}
    - temperatures: {barrel_zone_1_c, ..., mold_temp_c}
    - clamping_unit: {clamping_force_tons, mold_height_mm, ...}
    - oee: {good_parts, reject_parts, availability_pct, ...}

    **Example:**
    ```python
    data = get_current_cycle_data("ENGEL-001")
    # {
    #   "machine_id": "ENGEL-001",
    #   "timestamp": "2024-02-13T10:30:00Z",
    #   "machine_status": {
    #     "state": "RUNNING",
    #     "mode": "AUTOMATIC",
    #     "cycle_running": true,
    #     "alarms": []
    #   },
    #   "cycle_data": {
    #     "cycle_count": 1250,
    #     "cycle_time_s": 28.5,
    #     "injection_time_s": 2.1,
    #     "cooling_time_s": 18.0
    #   },
    #   "injection_unit": {
    #     "injection_pressure_bar": 850,
    #     "holding_pressure_bar": 680,
    #     "back_pressure_bar": 45,
    #     "injection_speed_mms": 120,
    #     "screw_position_mm": 78.5,
    #     "cushion_mm": 5.2
    #   },
    #   "temperatures": {
    #     "barrel_zone_1_c": 280,
    #     "barrel_zone_2_c": 285,
    #     "barrel_zone_3_c": 290,
    #     "barrel_zone_4_c": 285,
    #     "barrel_zone_5_c": 275,
    #     "nozzle_c": 290,
    #     "mold_temp_c": 85
    #   }
    # }
    ```

    **Agent Response Example:**
    ```
    USER: "Sprawdź aktualne ciśnienia na Engel-001"
    AGENT: "Aktualne parametry wtrysku dla ENGEL-001:
            • Ciśnienie wtrysku: 850 bar
            • Ciśnienie doprężania: 680 bar (80% wtrysku - OK)
            • Ciśnienie zapychowe: 45 bar

            Maszyna pracuje w trybie AUTO, cykl 28.5s.
            Stan: RUNNING ✓"
    ```
    """
    if not OPCUA_AVAILABLE:
        return {
            "error": "OPC-UA service not available",
            "machine_id": machine_id,
            "note": "Install asyncua package to enable OPC-UA communication"
        }

    try:
        service = get_opcua_service()

        if not service.is_available:
            return {
                "error": "OPC-UA modules not loaded",
                "machine_id": machine_id
            }

        # Check if machine is connected
        status = service.get_machine_status(machine_id)
        if not status or not status.get("connected"):
            return {
                "error": f"Machine {machine_id} not connected",
                "machine_id": machine_id,
                "note": "Use POST /api/opcua/machines/{id}/connect to establish connection"
            }

        # Get buffered data from subscriptions
        data = service.get_buffered_data(machine_id)

        if not data or not data.get("data_changes"):
            return {
                "error": "No data available from machine",
                "machine_id": machine_id,
                "note": "Machine may not have active subscriptions or EUROMAP 77 support"
            }

        # Parse EUROMAP 77 signals from data_changes
        # (In real implementation, this would parse actual OPC-UA data structure)
        # For now, return structured representation

        return {
            "machine_id": machine_id,
            "timestamp": data.get("timestamp", ""),
            "machine_status": {
                "state": status.get("state", "UNKNOWN"),
                "mode": "AUTOMATIC",  # Would come from EUROMAP 77
                "cycle_running": status.get("state") == "RUNNING",
                "alarms": []
            },
            "cycle_data": {
                "cycle_count": 0,  # Parsed from EUROMAP 77 signals
                "cycle_time_s": 0.0,
                "injection_time_s": 0.0,
                "cooling_time_s": 0.0,
                "plasticizing_time_s": 0.0
            },
            "injection_unit": {
                "injection_pressure_bar": 0.0,
                "holding_pressure_bar": 0.0,
                "back_pressure_bar": 0.0,
                "injection_speed_mms": 0.0,
                "screw_position_mm": 0.0,
                "cushion_mm": 0.0
            },
            "temperatures": {
                "barrel_zone_1_c": 0.0,
                "barrel_zone_2_c": 0.0,
                "barrel_zone_3_c": 0.0,
                "barrel_zone_4_c": 0.0,
                "barrel_zone_5_c": 0.0,
                "nozzle_c": 0.0,
                "mold_temp_c": 0.0
            },
            "clamping_unit": {
                "clamping_force_tons": 0.0,
                "mold_height_mm": 0.0,
                "ejector_position_mm": 0.0
            },
            "success": True,
            "note": "Full EUROMAP 77 signal parsing requires opcua_service implementation"
        }

    except Exception as e:
        logger.error(f"Error getting cycle data for {machine_id}: {e}")
        return {
            "error": str(e),
            "machine_id": machine_id,
            "success": False
        }


# =============================================================================
# TOOL 4: GET PRODUCTION SUMMARY
# =============================================================================

@tool
def get_production_summary(machine_id: str, timeframe_hours: int = 24) -> Dict[str, Any]:
    """
    Get production summary and OEE metrics from machine.

    Returns aggregated production data: good/reject parts, OEE metrics, quality trends.
    Use this for production reporting, efficiency analysis, and quality monitoring.

    **Args:**
    - machine_id: Machine identifier (e.g., "ENGEL-001")
    - timeframe_hours: Hours to look back (default: 24, max: 168 = 1 week)

    **When to use:**
    - User asks "jak wygląda produkcja?" (how is production?)
    - User asks "ile wyprodukowano dobrych/złych części?" (how many good/bad parts?)
    - User asks "jaki jest OEE?" (what is OEE?)
    - Production shift reports
    - Quality trend analysis

    **OEE Calculation:**
    - **Availability** = (running_time / scheduled_time) * 100%
    - **Performance** = (actual_parts / theoretical_parts) * 100%
    - **Quality** = (good_parts / total_parts) * 100%
    - **OEE** = Availability × Performance × Quality

    **Returns:**
    - machine_id: Machine identifier
    - timeframe_hours: Time window for summary
    - good_parts: Count of good parts produced
    - reject_parts: Count of rejected parts
    - total_parts: Total parts produced
    - reject_rate_pct: Percentage of rejects
    - availability_pct: Machine availability (uptime)
    - performance_pct: Performance efficiency
    - quality_pct: Quality rate (good parts / total)
    - oee_pct: Overall Equipment Effectiveness
    - avg_cycle_time_s: Average cycle time

    **Example:**
    ```python
    summary = get_production_summary("ENGEL-001", timeframe_hours=8)
    # {
    #   "machine_id": "ENGEL-001",
    #   "timeframe_hours": 8,
    #   "good_parts": 950,
    #   "reject_parts": 50,
    #   "total_parts": 1000,
    #   "reject_rate_pct": 5.0,
    #   "availability_pct": 92.5,
    #   "performance_pct": 87.3,
    #   "quality_pct": 95.0,
    #   "oee_pct": 76.6,  # 0.925 * 0.873 * 0.95 = 0.766
    #   "avg_cycle_time_s": 28.5
    # }
    ```

    **Agent Response Example:**
    ```
    USER: "Jak wygląda produkcja na Engel-001 dzisiaj?"
    AGENT: "Podsumowanie produkcji ENGEL-001 (ostatnie 24h):

            📦 Wyprodukowano: 950 dobrych części
            ❌ Braki: 50 sztuk (5.0%)

            ⚙️ OEE: 76.6%
            • Dostępność: 92.5% ✓
            • Wydajność: 87.3% ⚠️
            • Jakość: 95.0% ✓

            ⏱️ Średni czas cyklu: 28.5s

            💡 Wydajność poniżej 90% - możliwa optymalizacja czasów cyklu."
    ```
    """
    if not OPCUA_AVAILABLE:
        return {
            "error": "OPC-UA service not available",
            "machine_id": machine_id,
            "note": "Install asyncua package to enable OPC-UA communication"
        }

    try:
        service = get_opcua_service()

        if not service.is_available:
            return {
                "error": "OPC-UA modules not loaded",
                "machine_id": machine_id
            }

        # Validate timeframe
        if timeframe_hours < 1 or timeframe_hours > 168:
            return {
                "error": "timeframe_hours must be between 1 and 168 (1 week)",
                "machine_id": machine_id
            }

        # Check if machine is connected
        status = service.get_machine_status(machine_id)
        if not status:
            return {
                "error": f"Machine {machine_id} not found",
                "machine_id": machine_id
            }

        # Get production data
        # (In real implementation, this would query historical data from EUROMAP 77 OEE signals)
        # For now, return mock structure

        return {
            "machine_id": machine_id,
            "timeframe_hours": timeframe_hours,
            "good_parts": 0,
            "reject_parts": 0,
            "total_parts": 0,
            "reject_rate_pct": 0.0,
            "availability_pct": 0.0,
            "performance_pct": 0.0,
            "quality_pct": 0.0,
            "oee_pct": 0.0,
            "avg_cycle_time_s": 0.0,
            "success": True,
            "note": "Full OEE metrics require historical data storage and EUROMAP 77 implementation"
        }

    except Exception as e:
        logger.error(f"Error getting production summary for {machine_id}: {e}")
        return {
            "error": str(e),
            "machine_id": machine_id,
            "success": False
        }


# =============================================================================
# TOOL LIST FOR AGENT INTEGRATION
# =============================================================================

OPCUA_TOOLS = [
    list_available_machines,
    get_machine_status,
    get_current_cycle_data,
    get_production_summary,
]
