"""
examples/opcua_sim.py
A tiny OPC-UA server that serves a few plant-floor-like tags whose values drift
over time. Use it to exercise Hermes (and the Smith_Agentic MCP bridge) with no
real hardware:

    python examples/opcua_sim.py        # serves opc.tcp://localhost:4840

Tags (namespace index 2):
    ns=2;s=Temperature   deg F, random-walks around 72
    ns=2;s=MotorSpeed    RPM,   random-walks around 1750
    ns=2;s=Setpoint      writable target, default 75
"""
import asyncio
import random

from asyncua import Server, ua


async def main() -> None:
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://localhost:4840")
    server.set_server_name("Hermes OPC-UA Simulator")

    idx = await server.register_namespace("http://addisontech/hermes-sim")
    objects = server.nodes.objects

    temp = await objects.add_variable(ua.NodeId("Temperature", idx), "Temperature", 72.0)
    speed = await objects.add_variable(ua.NodeId("MotorSpeed", idx), "MotorSpeed", 1750.0)
    setpoint = await objects.add_variable(ua.NodeId("Setpoint", idx), "Setpoint", 75.0)
    for v in (temp, speed, setpoint):
        await v.set_writable()

    print(f"OPC-UA simulator on opc.tcp://localhost:4840  (namespace index {idx})", flush=True)
    print(f"  ns={idx};s=Temperature   ns={idx};s=MotorSpeed   ns={idx};s=Setpoint", flush=True)
    print("  Ctrl+C to stop", flush=True)

    t, s = 72.0, 1750.0
    async with server:
        while True:
            t = round(max(60.0, min(90.0, t + random.uniform(-0.8, 0.8))), 2)
            s = round(max(1600.0, min(1900.0, s + random.uniform(-15, 15))), 1)
            await temp.write_value(t)
            await speed.write_value(s)
            await asyncio.sleep(1.0)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
