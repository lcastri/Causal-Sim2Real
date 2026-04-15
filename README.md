
## Real-World Experiments

The framework was also evaluated in a real-world university setting. Two scenarios were staged to test the effectiveness of our approach when deployed on a real TIAGo robot: a busy <strong>poster session in a corridor</strong> and a <strong>social event in a kitchen</strong>.

Twenty participants took part in the data collection for the learning pipeline of our causal framework.

![INB map](https://github.com/lcastri/causal-sim2real/blob/website/static/images/INB-3floor-map-coloured.png)

### Scenario 1: Poster Session

#### Learning

<video controls width="640">
	<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos/S1-learning-screen.mp4" type="video/mp4">
</video>

The data collected during the poster session was used to update the conditional probability distributions of the causal model. The corridor waypoints used in the experiment had higher people density than other areas.

![S1 map](https://github.com/lcastri/causal-sim2real/blob/website/static/images/S1-map.png)

#### Inference

Robot Task: Navigate from the starting pink waypoint to the target green waypoint.

<table>
	<tr>
		<td style="vertical-align: top; padding-right: 12px;">
			<p><strong>Non-causal approach (baseline)</strong></p>
			<img src="https://github.com/lcastri/causal-sim2real/blob/website/static/gifs/S1-inference-noncausal-screen.gif" alt="S1 non-causal" style="max-width:100%; height:auto;">
		</td>
		<td style="vertical-align: top; padding-left: 12px;">
			<p><strong>Causal approach (Our)</strong></p>
			<img src="https://github.com/lcastri/causal-sim2real/blob/website/static/gifs/S1-inference-causal-screen.gif" alt="S1 causal" style="max-width:100%; height:auto;">
		</td>
	</tr>
	<tr>
        <td style="vertical-align: top; padding-right: 12px;">
			<video controls width="640">
            	<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos_noaudio/S1-inference-noncausal-blurred.mp4" type="video/mp4">
			</video>
        </td>
        <td style="vertical-align: top; padding-left: 12px;">
			<video controls width="640">
            	<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos_noaudio/S1-inference-causal-blurred.mp4" type="video/mp4">
			</video>
        </td>
    </tr>
</table>

The causal approach correctly identified the corridor as congested and chose a longer but clearer path, improving task success and safety.

### Scenario 2: Social Event

#### Learning

<video controls width="640">
	<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos/S2-learning-screen.mp4" type="video/mp4">
</video>

Data from the social event (kitchen) was used to further update the model. The kitchen waypoint showed a higher concentration of people.

![S2 map](static/images/S2-map.png)

#### Inference

Robot Task: Navigate from the starting pink waypoint to the target green waypoint.

<table>
	<tr>
		<td style="vertical-align: top; padding-right: 12px;">
			<p><strong>Non-causal approach (baseline)</strong></p>
			<img src="https://github.com/lcastri/causal-sim2real/blob/website/static/gifs/S2-inference-noncausal-screen.gif" alt="S2 non-causal" style="max-width:100%; height:auto;">
		</td>
		<td style="vertical-align: top; padding-left: 12px;">
			<p><strong>Causal approach (Our)</strong></p>
			<img src="https://github.com/lcastri/causal-sim2real/blob/website/static/gifs/S2-inference-causal-screen.gif" alt="S2 causal" style="max-width:100%; height:auto;">
		</td>
	</tr>
	<tr>
        <td style="vertical-align: top; padding-right: 12px;">
			<video controls width="640">
				<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos_noaudio/S2-inference-noncausal-blurred.mp4" type="video/mp4">
			</video>
        </td>
        <td style="vertical-align: top; padding-left: 12px;">
			<video controls width="640">
            	<source src="https://raw.githubusercontent.com/lcastri/causal-sim2real/website/static/videos_noaudio/S2-inference-causal-blurred.mp4" type="video/mp4">
			</video>
        </td>
    </tr>
</table>

Without causal reasoning the baseline attempts the shortest path through the crowded kitchen and often fails. The causal approach predicts the high people density and chooses a safer, more efficient alternative route.
