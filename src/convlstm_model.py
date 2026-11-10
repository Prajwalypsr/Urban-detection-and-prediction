
import torch
import torch.nn as nn


class ConvLSTMCell(nn.Module):
    """
    One ConvLSTM cell.

    Input:
        x:        [B, C, H, W]
        h, c:     [B, hidden_channels, H, W]
    """

    def __init__(self, input_channels, hidden_channels, kernel_size=3):
        super().__init__()

        self.hidden_channels = hidden_channels

        self.conv = nn.Conv2d(
            in_channels=input_channels + hidden_channels,
            out_channels=4 * hidden_channels,
            kernel_size=kernel_size,
            padding=kernel_size // 2
        )

    def forward(self, x, h, c):

        combined = torch.cat([x, h], dim=1)

        gates = self.conv(combined)

        i, f, o, g = torch.chunk(gates, 4, dim=1)

        i = torch.sigmoid(i)
        f = torch.sigmoid(f)
        o = torch.sigmoid(o)
        g = torch.tanh(g)

        c_next = f * c + i * g
        h_next = o * torch.tanh(c_next)

        return h_next, c_next


class ConvLSTM(nn.Module):
    """
    Single-layer ConvLSTM for urban growth prediction.

    Input:
        [B, T, H, W, C]

    Output:
        [B, 1, H, W]

    Output contains logits, not probabilities.
    """

    def __init__(
        self,
        input_channels=6,
        hidden_channels=32
    ):
        super().__init__()

        self.hidden_channels = hidden_channels

        self.convlstm = ConvLSTMCell(
            input_channels=input_channels,
            hidden_channels=hidden_channels,
            kernel_size=3
        )

        self.output_layer = nn.Conv2d(
            in_channels=hidden_channels,
            out_channels=1,
            kernel_size=1
        )

    def forward(self, x):

        if x.ndim != 5:
            raise ValueError(
                "Expected input shape [B,T,H,W,C]"
            )

        batch, timesteps, height, width, channels = x.shape

        if channels != 6:
            raise ValueError(
                f"Expected 6 input channels, got {channels}"
            )

        # Convert to PyTorch format: [B,T,C,H,W]
        x = x.permute(0, 1, 4, 2, 3).contiguous()

        # Initialize hidden and cell states
        h = torch.zeros(
            batch,
            self.hidden_channels,
            height,
            width,
            device=x.device,
            dtype=x.dtype
        )

        c = torch.zeros_like(h)

        # Process each historical observation
        for t in range(timesteps):

            h, c = self.convlstm(
                x[:, t],
                h,
                c
            )

        # Generate pixel-level urban prediction logits
        output = self.output_layer(h)

        return output


if __name__ == "__main__":

    print("=" * 60)
    print("CONVLSTM MODEL TEST")
    print("=" * 60)

    model = ConvLSTM(
        input_channels=6,
        hidden_channels=32
    )

    # Simulate one batch matching Phase 2 dimensions
    dummy_input = torch.randn(4, 2, 64, 64, 6)

    with torch.no_grad():
        prediction = model(dummy_input)

    print("Input shape :", tuple(dummy_input.shape))
    print("Output shape:", tuple(prediction.shape))

    print(
        "Parameters:",
        sum(p.numel() for p in model.parameters())
    )

    assert prediction.shape == (4, 1, 64, 64)

    print("\nMODEL TEST PASSED")
