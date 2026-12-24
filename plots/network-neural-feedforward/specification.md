# network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers

## Description

A feed-forward neural network architecture diagram draws each layer as a vertical column of circles, ordered from the input layer on the left to the output layer on the right, with every drawn unit linked to every drawn unit of the next layer. It shows at a glance how many layers a model has, how wide each layer is, and in which order data passes through them. Unlike general network graphs, no link list is needed: the layer order and the unit counts alone define every connection.

## Applications

- Teaching how a feed-forward network (multilayer perceptron) is built in a machine learning course
- Showing the architecture of a model in a paper or thesis
- Documenting the layers, widths and activations of a classifier in a project report

## Data

- `layer_order` (int) - position of the layer from input to output, for example 2
- `layer_name` (str) - the name shown at the layer, for example Hidden 1
- `layer_type` (str) - one of input, hidden or output
- `units` (int) - true number of units in the layer, for example 128
- `activation` (str, optional) - activation function of the layer, empty for the input layer, for example ReLU
- Size: 3 to 6 layers, one row per layer
- Example: a classifier for 28 by 28 pixel images of 10 digits: `1,Input,input,784,`; `2,Hidden 1,hidden,128,ReLU`; `3,Hidden 2,hidden,64,ReLU`; `4,Output,output,10,softmax`

## Notes

- Links join neighboring layers only, never two units of the same layer and never layers that are not adjacent
- A layer with too many units to draw shows some circles above and below a vertical ellipsis; the links run between the drawn circles only
- A layer never looks taller than a layer with more units; equal heights are fine
- Every layer states its name, its true unit count (not the number of drawn circles) and its activation where one is given, for example as a label above or below the column
- A printed number of fully connected layers leaves out the input layer, because no weights lead into it; a plain number of layers may include it
- Layers are evenly spaced along the horizontal axis, and each column is centered vertically
- Color separates input, hidden and output layers
- Links are fainter and thinner than the circles and lie behind them
- The diagram has no data axes, ticks or grid; position encodes only layer order and unit index
- Where a click hides circles, the links and the ellipsis that belong to them disappear too
- The layer labels stay readable while the pointer is over the diagram; where circles or ellipses have hover text, it names their layer and shows no bare x and y values
- Check values: drawn without an ellipsis, a network with 3, 4 and 2 units has 20 links, and one with 3, 4, 4 and 1 units has 32, equal to their weights without biases (cs231n, Neural Networks Part 1: https://cs231n.github.io/neural-networks-1/)
- Differs from `network-hierarchical`, which draws parent-child branches, and from `network-bipartite`, which draws listed links between two sets; here the layer order alone gives all links
- Reference: https://cs231n.github.io/neural-networks-1/

## What a good version looks like

- A good version shows: evenly spaced, vertically centered columns of circles ordered from input on the left to output on the right, with no data axes, ticks or grid.
- A good version shows: every drawn circle linked to every drawn circle of the next layer, with no links inside a layer or between layers that are not neighbors.
- A good version shows: a label at every layer with its name, its true unit count and its activation where one is given, so a layer drawn with fewer circles still states its real width.
- A good version shows: input, hidden and output layers in distinct colors, with links thinner and fainter than the circles and drawn behind them.
- Expected, not a defect: a dense mesh of crossing links between two wide layers, fewer circles drawn than a layer has units, and shortened layers of different width drawn equally tall.
- A good version shows: where a layer has too many units to draw, a vertical ellipsis between the circles drawn above and below it, and where the links form a dense mesh, every circle stays visible on top of it in both themes.
