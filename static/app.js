// app.js (Final Version with Playback Controls)

document.addEventListener('DOMContentLoaded', () => {
    console.log("DOM fully loaded. EchoVault frontend is running.");

    // --- STATE MANAGEMENT ---
    let tracksData = [];
    let currentTrackIndex = 0;
    let isShuffling = false;
    // Loop states: 'playlist' (default), 'one' (loop single track), 'off' (stop at end)
    let loopState = 'playlist'; 

    // --- ELEMENT SELECTORS ---
    const trackList = document.getElementById('track-list');
    const audioPlayer = document.getElementById('audio-player');
    const nowPlayingTitle = document.getElementById('now-playing-title');
    const prevBtn = document.getElementById('prev-btn');
    const nextBtn = document.getElementById('next-btn');
    const shuffleBtn = document.getElementById('shuffle-btn');
    const loopBtn = document.getElementById('loop-btn');
    const API_BASE_URL = '';



    // --- CORE PLAYBACK FUNCTIONS ---

    function playTrack(index) {
        if (index < 0 || index >= tracksData.length) return;
        currentTrackIndex = index;
        const track = tracksData[index];
        audioPlayer.src = track.filepath;
        nowPlayingTitle.textContent = `${track.artist} - ${track.title}`;
        audioPlayer.play().catch(error => console.error("Autoplay failed:", error));
        updateActiveTrackHighlight();
    }

    function playNext() {
        if (isShuffling) {
            let nextIndex;
            // Simple shuffle: pick a random track that isn't the current one.
            // This prevents playing the same song twice in a row.
            do {
                nextIndex = Math.floor(Math.random() * tracksData.length);
            } while (tracksData.length > 1 && nextIndex === currentTrackIndex);
            playTrack(nextIndex);
        } else {
            const nextIndex = (currentTrackIndex + 1) % tracksData.length;
            playTrack(nextIndex);
        }
    }

    function playPrevious() {
        // The "+ tracksData.length" is a trick to ensure the result is always positive
        const prevIndex = (currentTrackIndex - 1 + tracksData.length) % tracksData.length;
        playTrack(prevIndex);
    }

    // --- UI UPDATE FUNCTIONS ---

    function updateActiveTrackHighlight() {
        const listItems = trackList.querySelectorAll('li');
        listItems.forEach(item => item.classList.remove('active-track'));
        if (listItems[currentTrackIndex]) {
            listItems[currentTrackIndex].classList.add('active-track');
        }
    }

    // --- DATA FETCHING AND RENDERING ---

    async function fetchTracks() {
        // ... (this function is unchanged) ...
        try {
            const response = await fetch(`${API_BASE_URL}/tracks`);
            tracksData = await response.json();
            console.log("Tracks received:", tracksData);
            displayTracks(tracksData);
        } catch (error) {
            console.error("Failed to fetch tracks:", error);
        }
    }

    function displayTracks(tracks) {
        // ... (this function is unchanged) ...
        trackList.innerHTML = '';
        tracks.forEach((track, index) => {
            const listItem = document.createElement('li');
            listItem.textContent = `${track.artist} - ${track.title}`;
            listItem.dataset.index = index;
            trackList.appendChild(listItem);
        });
    }

    // --- EVENT LISTENERS ---

    // 1. Clicks on the track list
    trackList.addEventListener('click', (event) => {
        if (event.target && event.target.nodeName === 'LI') {
            const clickedIndex = parseInt(event.target.dataset.index, 10);
            playTrack(clickedIndex);
        }
    });

    // 2. Audio player events
    audioPlayer.addEventListener('ended', () => {
        // Logic for what to do when a song ends depends on the loopState
        switch (loopState) {
            case 'one':
                // Replay the current track
                audioPlayer.play();
                break;
            case 'playlist':
                // Play the next track in the sequence
                playNext();
                break;
            case 'off':
                if (currentTrackIndex < tracksData.length - 1) {
                    playNext();
                } else {
                    console.log("End of playlist reached.");
                }
                break;
        }
    });

    // 3. Control button clicks
    prevBtn.addEventListener('click', playPrevious);
    nextBtn.addEventListener('click', playNext);
    
    shuffleBtn.addEventListener('click', () => {

        console.log("Shuffle button clicked! The event listener is working."); 

        isShuffling = !isShuffling; // 1. Toggle the internal state (true/false)

        // 2. Toggle the visual feedback class based on the new state
        shuffleBtn.classList.toggle('active-control', isShuffling); 
        
        console.log(`Shuffle is now ${isShuffling ? 'ON' : 'OFF'}`);
    });

    loopBtn.addEventListener('click', () => {
    // This function now cycles through the three states using icons
        if (loopState === 'playlist') {
            // --- State becomes 'one' ---
            loopState = 'one';
            // Use innerHTML to set the "repeat-1" icon
            loopBtn.innerHTML = '<i class="fa-solid fa-repeat"><br>Loop 1</i>';
            // The button is already active, so no class change is needed.

        } else if (loopState === 'one') {
            // --- State becomes 'off' ---
            loopState = 'off';
            // Set the icon back to the default
            loopBtn.innerHTML = '<i class="fa-solid fa-repeat"></i>';
            // IMPORTANT: Remove the active class to show it's off
            loopBtn.classList.remove('active-control');

        } else { // loopState was 'off'
            // --- State becomes 'playlist' again ---
            loopState = 'playlist';
            // Set the icon back to the default
            loopBtn.innerHTML = '<i class="fa-solid fa-repeat"><br>Loop All</i>';
            // The icon is already correct, we just need to reactivate it.
            loopBtn.classList.add('active-control');
        }

        console.log(`Loop state is now: ${loopState}`);
    });
    
    // Set initial state for loop button
    loopBtn.classList.add('active-control');

    // --- INITIAL LOAD ---
    fetchTracks();
});