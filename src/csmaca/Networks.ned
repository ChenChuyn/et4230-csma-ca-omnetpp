// Mạng mô phỏng CSMA/CA (IEEE 802.11 DCF) – nhóm tự xây dựng trên INET 4.7.
package csmaca;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.inet.WirelessHost;
import inet.physicallayer.wireless.common.medium.UnitDiskRadioMedium;
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;

// N trạm cùng gửi về một trạm thu (sink) – tất cả nghe thấy nhau (không có nút ẩn).
network CsmaCaNet
{
    parameters:
        int numSta = default(10);
        @display("bgb=400,400");
    submodules:
        visualizer: IntegratedCanvasVisualizer { @display("p=40,40"); }
        configurator: Ipv4NetworkConfigurator { @display("p=40,100"); }
        radioMedium: UnitDiskRadioMedium { @display("p=40,160"); }
        sink: WirelessHost { @display("p=220,220;i=device/accesspoint"); }
        sta[numSta]: WirelessHost {
            @display("i=device/laptop");
            // N trạm đặt đều trên đường tròn bán kính 50 m quanh sink
            mobility.initialX = 220m + 50m * cos(2 * 3.14159265 * index / parent.numSta);
            mobility.initialY = 220m + 50m * sin(2 * 3.14159265 * index / parent.numSta);
            mobility.initialZ = 0m;
        }
}

// Cấu hình nút ẩn: staA và staC cùng thấy sink nhưng không nghe thấy nhau;
// staD ở giữa nghe thấy cả hai.
network HiddenNet
{
    parameters:
        @display("bgb=700,300");
    submodules:
        visualizer: IntegratedCanvasVisualizer { @display("p=40,40"); }
        configurator: Ipv4NetworkConfigurator { @display("p=40,100"); }
        radioMedium: UnitDiskRadioMedium { @display("p=40,160"); }
        sink: WirelessHost { @display("p=350,150;i=device/accesspoint"); }
        staA: WirelessHost { @display("p=100,150;i=device/laptop"); }
        staC: WirelessHost { @display("p=600,150;i=device/laptop"); }
        staD: WirelessHost { @display("p=350,260;i=device/laptop"); }
}
