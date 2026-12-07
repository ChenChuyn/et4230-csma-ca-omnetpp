// Mạng dùng chung cho cả 12 kịch bản CSMA/CA: đúng 4 nút không dây A, B, C, D (IEEE 802.11 DCF, ad-hoc).
// Vị trí, nút phát/nhận, lưu lượng và tham số radio của từng kịch bản đặt trong omnetpp.ini.

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.AdhocHost;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import csmaedu.MacStateVisualizer;

network CSMA4Nodes
{
    parameters:
        @display("bgb=1400,520;bgg=100,1,grey95;bgu=m");
    submodules:
        visualizer: IntegratedCanvasVisualizer { @display("p=60,490;is=vs"); }
        configurator: Ipv4NetworkConfigurator { @display("p=180,490;is=vs"); }
        radioMedium: Ieee80211ScalarRadioMedium { @display("p=300,490;is=vs"); }
        stateVis: MacStateVisualizer { @display("p=420,490;is=vs"); }  // chỉ tô màu trạng thái MAC, không can thiệp giao thức
        A: AdhocHost { @display("i=device/laptop"); }
        B: AdhocHost { @display("i=device/laptop"); }
        C: AdhocHost { @display("i=device/laptop"); }
        D: AdhocHost { @display("i=device/laptop"); }
}
