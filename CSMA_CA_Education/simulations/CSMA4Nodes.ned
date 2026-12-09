// Mạng dùng chung cho cả 12 kịch bản CSMA/CA: đúng 4 nút không dây A, B, C, D (IEEE 802.11 DCF, ad-hoc).
// Vị trí, nút phát/nhận, lưu lượng và tham số radio của từng kịch bản đặt trong omnetpp.ini.

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import csmaedu.MacStateVisualizer;
import csmaedu.PacketRayVisualizer;

network CSMA4Nodes
{
    parameters:
        @display("bgb=1550,600,white,#e2e8f0,1;bgu=m");
    submodules:
        visualizer: IntegratedCanvasVisualizer { @display("p=60,570;i=-;b=12,12,rect,#e2e8f0,#94a3b8,1"); }
        configurator: Ipv4NetworkConfigurator { @display("p=180,570;i=-;b=12,12,rect,#e2e8f0,#94a3b8,1"); }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=300,570;i=-;b=12,12,rect,#e2e8f0,#94a3b8,1"); }
        stateVis: MacStateVisualizer { @display("p=420,570;i=-;b=12,12,rect,#e2e8f0,#94a3b8,1"); }  // chỉ tô màu trạng thái MAC, không can thiệp giao thức
        rayVis: PacketRayVisualizer { @display("p=540,570;i=-;b=12,12,rect,#e2e8f0,#94a3b8,1"); }  // tia màu RTS/CTS/DATA/ACK từ nút phát tới nút lân cận
        A: AdhocHost { @display("i=-;b=50,50,oval,gray,#475569,2"); }
        B: AdhocHost { @display("i=-;b=50,50,oval,gray,#475569,2"); }
        C: AdhocHost { @display("i=-;b=50,50,oval,gray,#475569,2"); }
        D: AdhocHost { @display("i=-;b=50,50,oval,gray,#475569,2"); }
}
