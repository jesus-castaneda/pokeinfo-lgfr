let allPokemonData = [];

const searchInputEl = document.getElementById("pokemon-search");
const autocompleteListEl = document.getElementById("autocomplete-list");
const appEl = document.getElementById("pokedex-entry");
const loadingEl = document.getElementById("loading");

const spriteEl = document.getElementById("pokemon-sprite");
const nameEl = document.getElementById("pokemon-name");
const typesEl = document.getElementById("pokemon-types");
const weaknessesGridEl = document.getElementById("weaknesses-grid");
const levelUpMovesEl = document.getElementById("level-up-moves");
const otherMovesEl = document.getElementById("other-moves");

// On load, fetch the local JSON file
document.addEventListener("DOMContentLoaded", async () => {
    try {
        const res = await fetch("./pokemon_data.json");
        if (!res.ok) throw new Error("Failed to fetch local Pokemon data");
        allPokemonData = await res.json();
    } catch (err) {
        console.error(err);
        alert("Could not load local pokemon_data.json file.");
    }
});

let currentFocus = -1;

function populateDropdownList(matches) {
    autocompleteListEl.innerHTML = "";
    currentFocus = -1;

    if (matches.length > 0) {
        autocompleteListEl.classList.remove("hidden");
    } else {
        autocompleteListEl.classList.add("hidden");
    }

    matches.forEach(p => {
        const itemEl = document.createElement("div");
        itemEl.className = "autocomplete-item";

        const paddedId = String(p.id).padStart(3, '0');

        itemEl.innerHTML = `
            <img src="https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/versions/generation-vii/icons/${p.id}.png" alt="icon" style="width: 32px; height: 32px; object-fit: contain;">
            <span class="id-number">#${paddedId}</span>
            <span class="name">${p.name}</span>
        `;

        itemEl.addEventListener("click", (e) => {
            selectPokemon(p.id);
            closeAllLists();
            e.stopPropagation();
        });

        autocompleteListEl.appendChild(itemEl);
    });
}

// Show all options on click or focus
searchInputEl.addEventListener("focus", function () {
    if (this.value === "") {
        populateDropdownList(allPokemonData);
    } else {
        // trigger input filter if there's already text
        this.dispatchEvent(new Event('input'));
    }
});

searchInputEl.addEventListener("click", function () {
    this.value = "";
    populateDropdownList(allPokemonData);
});

searchInputEl.addEventListener("input", function () {
    const val = this.value;
    if (!val) {
        populateDropdownList(allPokemonData);
        return;
    }

    let matches = allPokemonData.filter(p =>
        p.name.toLowerCase().startsWith(val.toLowerCase()) ||
        String(p.id).includes(val)
    );
    populateDropdownList(matches);
});

// Keyboard navigation
searchInputEl.addEventListener("keydown", function (e) {
    let items = autocompleteListEl.getElementsByClassName("autocomplete-item");
    if (e.key === "ArrowDown") {
        currentFocus++;
        addActive(items);
    } else if (e.key === "ArrowUp") {
        currentFocus--;
        addActive(items);
    } else if (e.key === "Enter") {
        e.preventDefault();
        if (currentFocus > -1) {
            if (items) items[currentFocus].click();
        } else if (items.length > 0) {
            items[0].click(); // Defaults to first if none highlighted
        }
    }
});

function addActive(items) {
    if (!items || items.length === 0) return false;
    removeActive(items);
    if (currentFocus >= items.length) currentFocus = 0;
    if (currentFocus < 0) currentFocus = (items.length - 1);
    items[currentFocus].classList.add("active");
    // scroll to active item
    items[currentFocus].scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function removeActive(items) {
    for (let i = 0; i < items.length; i++) {
        items[i].classList.remove("active");
    }
}

function closeAllLists(elmnt) {
    if (elmnt !== searchInputEl) {
        autocompleteListEl.innerHTML = "";
        autocompleteListEl.classList.add("hidden");
    }
}

document.addEventListener("click", function (e) {
    closeAllLists(e.target);
});

function selectPokemon(pokemonId) {
    const data = allPokemonData.find(p => p.id === pokemonId);
    if (!data) return;

    // Update the input field text
    searchInputEl.value = data.name.charAt(0).toUpperCase() + data.name.slice(1);

    appEl.classList.add("hidden");
    loadingEl.classList.remove("hidden");

    setTimeout(() => {
        renderPokemon(data);
        loadingEl.classList.add("hidden");
        appEl.classList.remove("hidden");
    }, 50);
}

function renderPokemon(data) {
    // 1. Profile Info
    spriteEl.src = `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${data.id}.png`;
    nameEl.textContent = data.name;

    // 2. Types
    typesEl.innerHTML = "";
    [data.type_1, data.type_2].filter(Boolean).forEach(type => {
        const badge = document.createElement("div");
        badge.className = "type-badge";
        badge.textContent = type;
        badge.style.backgroundColor = `var(--type-${type})`;
        typesEl.appendChild(badge);
    });

    // 3. Weaknesses
    weaknessesGridEl.innerHTML = "";
    if (data.weaknesses) {
        const sortedWeaknesses = Object.entries(data.weaknesses).sort((a, b) => b[1] - a[1]);
        for (const [type, multiplier] of sortedWeaknesses) {
            const item = document.createElement("div");
            item.className = "weakness-item";

            const typeLabel = document.createElement("span");
            typeLabel.className = "type-badge";
            typeLabel.textContent = type;
            typeLabel.style.backgroundColor = `var(--type-${type})`;
            typeLabel.style.transform = "scale(0.8)";

            const multLabel = document.createElement("span");

            let multClass = 'neutral';
            if (multiplier > 1) multClass = 'weak';
            else if (multiplier < 1 && multiplier > 0) multClass = 'resist';
            else if (multiplier === 0) multClass = 'immune';

            multLabel.className = `multiplier ${multClass}`;
            multLabel.textContent = `${multiplier}x`;

            item.appendChild(typeLabel);
            item.appendChild(multLabel);
            weaknessesGridEl.appendChild(item);
        }
    }

    // 4. Moves
    renderMoves(levelUpMovesEl, data.moves.level_up, true);
    renderMoves(otherMovesEl, data.moves.other, false);
}

function renderMoves(container, movesList, isLevelUp) {
    container.innerHTML = "";
    if (!movesList || movesList.length === 0) {
        container.innerHTML = "<div style='padding: 12px; color: var(--text-muted);'>No moves found.</div>";
        return;
    }

    movesList.forEach(move => {
        const moveEl = document.createElement("div");
        moveEl.className = "move-item";

        const nameEl = document.createElement("span");
        nameEl.className = "move-name";
        nameEl.textContent = move.name.replace('-', ' ');

        const detailEl = document.createElement("span");
        detailEl.className = "move-level";

        if (isLevelUp) {
            detailEl.textContent = `Lv. ${move.level_learned}`;
        } else {
            detailEl.textContent = move.learn_method.replace('-', ' ');
            detailEl.style.textTransform = "capitalize";
        }

        moveEl.appendChild(nameEl);
        moveEl.appendChild(detailEl);
        container.appendChild(moveEl);
    });
}
