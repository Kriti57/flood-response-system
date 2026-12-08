# Routing scenario results

Routes use `module_d_routing/data/road_network_grid_15km.graphml`; flood-blocked edges are derived from zone-polygon intersections at the routing threshold (0.50). Scenario flood percentages follow `shared/scenarios.json` and the flood output from Module A.

| Scenario | Assignments | Routes found | Unreachable (count) |
|---|---:|---:|---:|
| 1. Moderate flood | 16 | 16 | 0 |
| 2. Severe flood | 16 | 8 | 8 |
| 3. Severe flood + fewer resources | 7 | 4 | 3 |

Unreachable assignments are counted as scenario results rather than treated as a run failure. Their IDs are listed below; route JSON contains only reachable routes, each matching the shared routing schema.

### Scenario 1

- Unreachable resources: None.

### Scenario 2

- Unreachable resources: RescueTeam-1, RescueTeam-2, RescueTeam-3, RescueTeam-4, RescueTeam-5, Boat-1, Boat-2, Boat-3.

### Scenario 3

- Unreachable resources: RescueTeam-1, RescueTeam-2, Boat-1.
- Resource selection: rounded down per type to avoid exceeding half of an indivisible fleet; {"ambulance": [4, 8, ["Ambulance-1", "Ambulance-2", "Ambulance-3", "Ambulance-4"]], "boat": [1, 3, ["Boat-1"]], "rescue_team": [2, 5, ["RescueTeam-1", "RescueTeam-2"]]}.
