import asyncio
import json
import websockets
import cl  # SDK oficial de Cortical Labs

async def handler(websocket):
    print("\n[+] ¡Iniciando bucle con Aprendizaje por Refuerzo Neuronal!")
    
    with cl.open() as neurons:
        print("[*] Entorno neuronal y sistema de refuerzo activo.")
        
        # INSPECCIÓN DE MÉTODOS REALES: Imprime en consola los métodos disponibles del SDK
        available_methods = [m for m in dir(neurons) if not m.startswith('_')]
        print("[DEBUG] Métodos reales disponibles en el objeto 'neurons':", available_methods)
        
        # Variables de estado para el "aprendizaje" adaptativo por carril
        lane_weights = [1.0, 1.0, 1.0]
        current_player_lane = 1
        
        try:
            async for message in websocket:
                game_data = json.loads(message)
                
                balones = game_data.get('activeBalls', [])
                current_player_lane = game_data.get('playerLane', current_player_lane)
                
                # 1. EVALUAR RENDIMIENTO PASADO (Feedback Loop / Refuerzo)
                balon_critico = next((b for b in balones if b['row'] >= 2), None)
                if balon_critico:
                    target_lane = balon_critico['lane']
                    
                    feedback_data = [{"channel": target_lane, "amplitude": 200}]
                    
                    if target_lane == current_player_lane:
                        lane_weights[target_lane] += 0.1
                    else:
                        lane_weights[current_player_lane] = max(0.2, lane_weights[current_player_lane] - 0.2)
                        feedback_data = [{"channel": current_player_lane, "amplitude": 50}]
                    
                    # Envío de refuerzo utilizando el método que se detecte o una alternativa común si ya conoces el nombre
                    if hasattr(neurons, 'stimulate'):
                        neurons.stimulate(feedback_data)
                    elif hasattr(neurons, 'send'):
                        neurons.send(feedback_data)
                    elif hasattr(neurons, 'input'):
                        neurons.input(feedback_data)

                # 2. ENVIAR ESTÍMULO ACTUAL BASADO EN POSICIÓN Y PESOS ADAPTATIVOS
                stim_data = []
                for balon in balones:
                    if balon['row'] >= 1:
                        canal = balon['lane']
                        amp = int(150 * lane_weights[canal])
                        stim_data.append({"channel": canal, "amplitude": amp})
                
                if stim_data:
                    if hasattr(neurons, 'stimulate'):
                        neurons.stimulate(stim_data)
                    elif hasattr(neurons, 'send'):
                        neurons.send(stim_data)
                    elif hasattr(neurons, 'input'):
                        neurons.input(stim_data)
                
                # 3. LEER RESPUESTA DE LOS SPIKES
                spikes = neurons.read(1) if hasattr(neurons, 'read') else [0, 0, 0]
                
                # 4. TOMA DE DECISIONES
                if isinstance(spikes, list) and len(spikes) >= 3:
                    target_lane = spikes.index(max(spikes[:3]))
                else:
                    target_lane = balon_critico['lane'] if balon_critico else current_player_lane

                accion = "WAIT"
                if target_lane < current_player_lane:
                    accion = "LEFT"
                elif target_lane > current_player_lane:
                    accion = "RIGHT"

                # 5. ENVIAR ACCIÓN AL JUEGO HTML
                await websocket.send(json.dumps({
                    "accion": accion,
                    "target_lane": target_lane,
                    "weights": lane_weights
                }))
                
        except websockets.exceptions.ConnectionClosed:
            print("[-] Conexión cerrada con el juego.")

async def main():
    async with websockets.serve(handler, "localhost", 8765):
        print("Servidor WebSocket con Refuerzo corriendo en ws://localhost:8765")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())