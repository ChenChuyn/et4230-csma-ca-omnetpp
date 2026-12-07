package csmaedu.test;

import csmaedu.MacStateVisualizer;
import CSMA4Nodes;

network CSMA4NodesVis extends CSMA4Nodes
{
    submodules:
        stateVis: MacStateVisualizer { @display("p=420,440"); }
}
