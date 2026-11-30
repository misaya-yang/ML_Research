This folder contains the data used to generate the plots from Figures 2 and 3.
* ari_trajectories.json: Contains the biased trajectories of capped ARI scores and the relevant annealing schedules.
* ari_unbiased_samples.json: Contains unbiased IID samples of the ARI scores.
* log_probs_trajectories.json: Contains the biased trajectories of capped ARI scores and the relevant annealing schedules.
* log_probs_unbiased_samples.json: Contains unbiased IID samples of the ARI scores.

This data is formatted identically to the output of the last two cells of sampling_examples.ipynb, and as such can be loaded in reweighting_example.ipynb to recreate the figures from the paper. Extract log_probs_unbiased_samples.zip to access the data.