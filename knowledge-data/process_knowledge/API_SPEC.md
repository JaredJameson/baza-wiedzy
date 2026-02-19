# API Specification - Injection Molding Assistant

## Base URL

```
Development: http://localhost:8000/api
Production: https://api.injection-assistant.example.com/api
```

## Authentication

For MVP: No authentication required (local deployment)
Future: JWT Bearer token in Authorization header

---

## Chat Endpoints

### POST /chat

Main RAG endpoint - send a message and get AI response.

**Request:**
```json
{
  "query": "Jakie parametry wtrysku dla PA66-GF30?",
  "session_id": "uuid-optional",
  "context": {
    "material_id": "PA66_GF30",
    "machine_id": "ENGEL_V200",
    "cad_model_id": "uuid-of-uploaded-model"
  }
}
```

**Response:**
```json
{
  "message_id": 123,
  "session_id": "uuid",
  "response": {
    "content": "## Parametry wtrysku PA66-GF30\n\n### Temperatura...",
    "intent": "parameters",
    "agent_used": "parameters_agent",
    "confidence": 0.91,
    "sources": [
      {
        "type": "material",
        "id": "PA66_GF30",
        "relevance": 0.94
      }
    ],
    "retrieval_iterations": 1,
    "warnings": []
  },
  "geometry_highlights": [
    {
      "type": "warning",
      "feature": "rib_001",
      "message": "Rib thickness 2.1mm exceeds 67% rule",
      "coordinates": [10.5, 20.3, 5.0]
    }
  ]
}
```

**Error Response:**
```json
{
  "error": {
    "code": "INSUFFICIENT_CONTEXT",
    "message": "Could not find relevant information for this query",
    "details": {
      "relevance_score": 0.35,
      "suggested_queries": ["PA66 processing parameters", "polyamide injection molding"]
    }
  }
}
```

### GET /chat/sessions

List user's chat sessions.

**Response:**
```json
{
  "sessions": [
    {
      "id": "uuid",
      "created_at": "2025-01-15T10:30:00Z",
      "updated_at": "2025-01-15T11:45:00Z",
      "message_count": 12,
      "context": {
        "material_id": "PA66_GF30",
        "cad_model_id": "uuid"
      },
      "last_message_preview": "Jak zmniejszyć wypaczenia..."
    }
  ],
  "total": 5
}
```

### GET /chat/sessions/{session_id}

Get full chat session with all messages.

**Response:**
```json
{
  "session": {
    "id": "uuid",
    "created_at": "2025-01-15T10:30:00Z",
    "context": {
      "material_id": "PA66_GF30"
    },
    "messages": [
      {
        "id": 1,
        "role": "user",
        "content": "Parametry dla PA66-GF30",
        "created_at": "2025-01-15T10:30:00Z"
      },
      {
        "id": 2,
        "role": "assistant",
        "content": "## Parametry wtrysku PA66-GF30...",
        "confidence": 0.91,
        "sources": [...],
        "created_at": "2025-01-15T10:30:02Z"
      }
    ]
  }
}
```

### DELETE /chat/sessions/{session_id}

Delete a chat session.

**Response:**
```json
{
  "success": true,
  "deleted_session_id": "uuid"
}
```

---

## Materials Endpoints

### GET /materials

List all materials with optional filtering.

**Query Parameters:**
- `family` - Filter by polymer family (PA, PC, ABS, PP, etc.)
- `type` - Filter by type (amorphous, semi_crystalline, filled)
- `search` - Text search in name, keywords
- `requires_drying` - Filter by drying requirement (true/false)
- `limit` - Max results (default: 50)
- `offset` - Pagination offset

**Response:**
```json
{
  "materials": [
    {
      "id": "PA66_GF30",
      "name": "PA66-GF30",
      "polymer_family": "PA",
      "polymer_type": "filled",
      "shrinkage_typical": 0.4,
      "requires_drying": true,
      "hdt_C": 250
    }
  ],
  "total": 52,
  "limit": 50,
  "offset": 0
}
```

### GET /materials/{material_id}

Get full material datasheet.

**Response:**
```json
{
  "material": {
    "id": "PA66_GF30",
    "name": "PA66-GF30",
    "trade_names": ["Ultramid A3WG6", "Zytel 70G30"],
    "manufacturers": ["BASF", "DuPont"],
    "polymer_family": "PA",
    "polymer_type": "filled",
    
    "thermal_properties": {
      "Tg_C": 60,
      "Tm_C": 260,
      "HDT_A_C": 250,
      "thermal_conductivity_W_mK": 0.40,
      "thermal_diffusivity_mm2_s": 0.14,
      "density_g_cm3": 1.36
    },
    
    "processing_params": {
      "melt_temp_min_C": 275,
      "melt_temp_max_C": 300,
      "melt_temp_optimal_C": 290,
      "mold_temp_min_C": 80,
      "mold_temp_max_C": 120,
      "mold_temp_optimal_C": 100,
      "injection_pressure_min_bar": 1000,
      "injection_pressure_max_bar": 1800,
      "injection_speed": "medium",
      "back_pressure_bar": 30
    },
    
    "drying_params": {
      "required": true,
      "temperature_C": 80,
      "time_hours": 4,
      "max_moisture_percent": 0.15,
      "dryer_type": "dehumidifying"
    },
    
    "shrinkage_data": {
      "flow_min_percent": 0.2,
      "flow_max_percent": 0.6,
      "flow_typical_percent": 0.4,
      "transverse_min_percent": 0.6,
      "transverse_max_percent": 1.2,
      "transverse_typical_percent": 0.9,
      "is_anisotropic": true,
      "anisotropy_ratio": 2.25
    },
    
    "tolerance_group": "TG5",
    
    "warnings": [
      "WYSOKA ANIZOTROPIA SKURCZU (2.25x) - glowna przyczyna wypaczen!",
      "Nizsze przeciwcisnienie (30 bar) - ochrona wlokien"
    ],
    
    "tips": [
      "Wyrownaj temperatury obu polowek formy",
      "Uzyj wielu przewezek dla rownomiernej orientacji wlokien"
    ],
    
    "applications": [
      "Elementy pod maska samochodu",
      "Uchwyty silnika"
    ]
  }
}
```

### GET /materials/{material_id}/compare/{other_material_id}

Compare two materials.

**Response:**
```json
{
  "comparison": {
    "materials": ["PA66_GF30", "PBT_GF30"],
    "properties": {
      "HDT_A_C": {"PA66_GF30": 250, "PBT_GF30": 210, "winner": "PA66_GF30"},
      "shrinkage_flow": {"PA66_GF30": 0.4, "PBT_GF30": 0.3, "winner": "PBT_GF30"},
      "drying_time_h": {"PA66_GF30": 4, "PBT_GF30": 3, "winner": "PBT_GF30"}
    },
    "recommendation": "PA66_GF30 for higher temperature applications, PBT_GF30 for faster processing"
  }
}
```

---

## Calculations Endpoints

### POST /calculations/clamping-force

Calculate required clamping force.

**Request:**
```json
{
  "projected_area_cm2": 150,
  "material_id": "ABS",
  "cavity_pressure_bar": 400,
  "safety_factor": 1.1,
  "num_cavities": 2
}
```

**Response:**
```json
{
  "result": {
    "clamping_force_kN": 1320,
    "clamping_force_ton": 135,
    "suggested_machine_ton": 150,
    "formula_used": "F004_clamping_force",
    "calculation_steps": [
      "A_total = 150 cm² × 2 = 300 cm²",
      "F = 300 × 400 × 0.1 × 1.1 = 1320 kN",
      "F = 1320 / 9.81 = 135 ton"
    ]
  }
}
```

### POST /calculations/cooling-time

Calculate cooling time.

**Request:**
```json
{
  "wall_thickness_mm": 2.5,
  "material_id": "PA66_GF30",
  "melt_temp_C": 290,
  "mold_temp_C": 100,
  "ejection_temp_C": 120
}
```

**Response:**
```json
{
  "result": {
    "cooling_time_s": 12.4,
    "formula_used": "F011_cooling_time_menges",
    "thermal_diffusivity_used": 0.14,
    "sensitivity": {
      "per_mm_thickness": "+3.2s",
      "per_10C_mold_temp": "-0.8s"
    }
  }
}
```

### POST /calculations/tolerance

Calculate DIN 16742 tolerance.

**Request:**
```json
{
  "dimension_mm": 85,
  "material_id": "POM",
  "dimension_type": "A",
  "series": 2
}
```

**Response:**
```json
{
  "result": {
    "tolerance_mm": 1.08,
    "upper_deviation_mm": 0.54,
    "lower_deviation_mm": -0.54,
    "tolerance_group": "TG5",
    "formatted": "85 ±0.54 mm",
    "standard": "DIN 16742:2013"
  }
}
```

### POST /calculations/cycle-time

Calculate total cycle time.

**Request:**
```json
{
  "wall_thickness_mm": 2.0,
  "material_id": "ABS",
  "shot_volume_cm3": 150,
  "machine_dry_cycle_s": 2.5
}
```

**Response:**
```json
{
  "result": {
    "total_cycle_s": 28.5,
    "breakdown": {
      "dry_cycle_s": 2.5,
      "injection_s": 1.9,
      "holding_s": 5.0,
      "cooling_s": 16.6,
      "ejection_s": 2.5
    },
    "bottleneck": "cooling",
    "parts_per_hour": 126,
    "optimization_tips": [
      "Cooling is 58% of cycle - consider conformal cooling"
    ]
  }
}
```

---

## Machines Endpoints

### GET /machines

List all machines with filtering.

**Query Parameters:**
- `manufacturer` - Filter by manufacturer (ENGEL, KraussMaffei, Haitian, etc.)
- `type` - Filter by type (hydraulic, electric, hybrid, two_platen)
- `min_clamping_ton` - Minimum clamping force
- `max_clamping_ton` - Maximum clamping force
- `min_shot_cm3` - Minimum shot volume
- `search` - Text search

**Response:**
```json
{
  "machines": [
    {
      "id": "ENGEL_V200",
      "manufacturer": "ENGEL",
      "model": "victory 200",
      "type": "hydraulic",
      "clamping_force_ton": 200,
      "shot_volume_cm3": 314,
      "price_range_eur": {"min": 150000, "max": 220000}
    }
  ],
  "total": 112
}
```

### GET /machines/{machine_id}

Get full machine specifications.

### POST /machines/select

Select best machine for requirements.

**Request:**
```json
{
  "required_clamping_ton": 150,
  "required_shot_cm3": 200,
  "mold_dimensions_mm": {"width": 400, "height": 350},
  "mold_height_mm": 350,
  "preferences": {
    "type": "electric",
    "manufacturer": null,
    "max_price_eur": 300000
  }
}
```

**Response:**
```json
{
  "recommendations": [
    {
      "machine_id": "ENGEL_EM200",
      "score": 95,
      "reasons": [
        "Clamping force 200t - 33% reserve",
        "Shot capacity 314cm³ - 64% utilization (optimal)",
        "Electric type matches preference",
        "Within budget"
      ],
      "warnings": []
    },
    {
      "machine_id": "KRAUSS_PX200",
      "score": 92,
      "reasons": [...]
    }
  ]
}
```

### POST /machines/compare

Compare multiple machines.

**Request:**
```json
{
  "machine_ids": ["ENGEL_V200", "ENGEL_EM200", "HAITIAN_MA2000"]
}
```

**Response:**
```json
{
  "comparison": {
    "machines": ["ENGEL_V200", "ENGEL_EM200", "HAITIAN_MA2000"],
    "specs": {
      "clamping_force_ton": [200, 200, 200],
      "shot_volume_cm3": [314, 314, 254],
      "dry_cycle_s": [2.2, 1.6, 2.4],
      "energy_kWh_kg": [0.40, 0.25, 0.50],
      "price_avg_eur": [185000, 270000, 85000]
    }
  }
}
```

---

## CAD Models Endpoints

### POST /models/upload

Upload a CAD file for processing.

**Request:**
- Content-Type: multipart/form-data
- Field: `file` - STEP, IGES, or STL file
- Field: `lod` - LOD level (low, medium, high) - optional, default: medium

**Response:**
```json
{
  "model_id": "uuid",
  "filename": "housing_v3.step",
  "format": "step",
  "status": "pending",
  "created_at": "2025-01-15T10:30:00Z"
}
```

### GET /models/{model_id}/status

Get processing status.

**Response (processing):**
```json
{
  "model_id": "uuid",
  "status": "processing",
  "progress": 45,
  "stage": "tessellation",
  "estimated_completion_s": 12
}
```

**Response (completed):**
```json
{
  "model_id": "uuid",
  "status": "completed",
  "progress": 100,
  "geometry_url": "/models/uuid/geometry?lod=medium",
  "metadata": {
    "volume_mm3": 125000,
    "surface_area_mm2": 45000,
    "bounding_box": {
      "min": [0, 0, 0],
      "max": [120, 80, 25]
    },
    "units": "mm",
    "triangle_count": {
      "low": 5200,
      "medium": 24000,
      "high": 98000
    }
  }
}
```

### GET /models/{model_id}/geometry

Get glTF geometry for rendering.

**Query Parameters:**
- `lod` - Level of detail (low, medium, high)

**Response:**
- Content-Type: model/gltf-binary
- Binary glTF file

### DELETE /models/{model_id}

Delete uploaded model.

---

## Geometry Analysis Endpoints

### POST /geometry/{model_id}/analyze

Run full DFM analysis on uploaded model.

**Request:**
```json
{
  "material_id": "PA66_GF30",
  "analyses": ["wall_thickness", "draft_angles", "undercuts", "ribs", "projected_area"]
}
```

**Response:**
```json
{
  "model_id": "uuid",
  "material_id": "PA66_GF30",
  "analysis": {
    "wall_thickness": {
      "min_mm": 1.2,
      "max_mm": 3.8,
      "avg_mm": 2.1,
      "std_mm": 0.6,
      "distribution": [...],
      "issues": [
        {
          "type": "variation",
          "severity": "warning",
          "message": "Wall thickness varies by 3.2x (1.2-3.8mm)",
          "recommendation": "Risk of sink marks and warpage. Consider coring thick sections.",
          "affected_region": {
            "center": [45, 30, 12],
            "radius": 15
          }
        }
      ]
    },
    
    "draft_angles": {
      "min_degrees": 0.3,
      "faces_with_insufficient_draft": 12,
      "issues": [
        {
          "type": "insufficient_draft",
          "severity": "error",
          "message": "12 faces have draft angle < 1°",
          "recommendation": "Minimum 1° draft required, 2° recommended for textured surfaces",
          "affected_faces": [...]
        }
      ]
    },
    
    "undercuts": {
      "detected": true,
      "count": 2,
      "issues": [
        {
          "type": "undercut",
          "severity": "info",
          "message": "Undercut detected - requires side action or lifter",
          "mechanism_suggested": "slide",
          "direction": [1, 0, 0],
          "affected_region": {...}
        }
      ]
    },
    
    "ribs": {
      "count": 8,
      "issues": [
        {
          "type": "rib_too_thick",
          "severity": "warning",
          "message": "Rib thickness 2.1mm is 84% of base wall (2.5mm). Max recommended: 67%",
          "recommendation": "Reduce rib thickness to 1.67mm or less",
          "affected_feature": {
            "id": "rib_003",
            "position": [55, 40, 0]
          }
        }
      ]
    },
    
    "projected_area": {
      "xy_cm2": 96,
      "xz_cm2": 30,
      "yz_cm2": 20,
      "optimal_parting_direction": "Z",
      "estimated_clamping_force_ton": {
        "PA66_GF30": 58,
        "ABS": 42,
        "PP": 35
      }
    }
  },
  
  "summary": {
    "total_issues": 15,
    "by_severity": {
      "error": 1,
      "warning": 8,
      "info": 6
    },
    "moldability_score": 72,
    "recommendation": "Address draft angle issues before tooling. Consider design changes for rib thickness."
  }
}
```

### GET /geometry/{model_id}/wall-thickness

Get wall thickness analysis only.

### GET /geometry/{model_id}/draft-angles

Get draft angle analysis only.

### GET /geometry/{model_id}/undercuts

Get undercut detection only.

### GET /geometry/{model_id}/projected-area

Get projected area calculations.

---

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `INVALID_REQUEST` | 400 | Malformed request body |
| `MATERIAL_NOT_FOUND` | 404 | Material ID does not exist |
| `MACHINE_NOT_FOUND` | 404 | Machine ID does not exist |
| `MODEL_NOT_FOUND` | 404 | CAD model ID does not exist |
| `UNSUPPORTED_FORMAT` | 400 | File format not supported |
| `FILE_TOO_LARGE` | 413 | File exceeds 50MB limit |
| `CONVERSION_FAILED` | 500 | CAD conversion error |
| `INSUFFICIENT_CONTEXT` | 422 | RAG could not find relevant info |
| `CALCULATION_ERROR` | 422 | Invalid parameters for calculation |
| `RATE_LIMITED` | 429 | Too many requests |

---

## WebSocket (Future)

### WS /ws/chat/{session_id}

Real-time chat with streaming responses.

**Client → Server:**
```json
{
  "type": "message",
  "content": "Parametry dla PA66?"
}
```

**Server → Client (streaming):**
```json
{
  "type": "chunk",
  "content": "## Parametry"
}
```

```json
{
  "type": "chunk",
  "content": " wtrysku PA66\n\n"
}
```

```json
{
  "type": "complete",
  "message_id": 123,
  "confidence": 0.91,
  "sources": [...]
}
```
