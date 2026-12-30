import Autocomplete from "@mui/material/Autocomplete";
import TextField from "@mui/material/TextField";
import { useEffect, useRef, useState } from "react";
import { searchPlaces } from "../api";
import type { Place } from "../types";

const TYPING_PAUSE_MS = 250;
const MIN_SEARCH_LENGTH = 2;
const NOTHING_FOUND = { text: "", places: [] as Place[] };

interface Props {
  label: string;
  placeholder: string;
  examples: Place[];
  value: Place;
  error?: string;
  onChange: (place: Place) => void;
}

export function PlaceInput({ label, placeholder, examples, value, error, onChange }: Props) {
  const [found, setFound] = useState(NOTHING_FOUND);
  const timer = useRef<number>(undefined);
  const search = useRef<AbortController>(null);

  // Before typing, and again once a place is picked, so it is quick to try another one.
  const showExamples = !value.name || value.lat !== undefined;

  const stopSearch = () => {
    clearTimeout(timer.current);
    search.current?.abort();
  };
  useEffect(() => stopSearch, []);

  function handleTyping(name: string) {
    onChange({ name });
    stopSearch();
    if (name.trim().length < MIN_SEARCH_LENGTH) {
      setFound(NOTHING_FOUND);
      return;
    }
    timer.current = window.setTimeout(async () => {
      const controller = new AbortController();
      search.current = controller;
      try {
        const places = await searchPlaces(name, controller.signal);
        setFound({ text: name, places });
      } catch {
        // Suggestions are a convenience. The typed name is looked up again on submit.
        if (!controller.signal.aborted) setFound(NOTHING_FOUND);
      }
    }, TYPING_PAUSE_MS);
  }

  function handlePick(picked: Place | string) {
    stopSearch();
    if (typeof picked !== "string") return onChange(picked);
    // Enter sends the typed text, even with a suggestion highlighted. Take that suggestion,
    // unless the list still belongs to earlier text.
    const highlighted = found.text === picked ? found.places[0] : undefined;
    onChange(highlighted ?? { name: picked });
  }

  return (
    <Autocomplete
      freeSolo
      disableClearable
      openOnFocus
      selectOnFocus
      autoHighlight={!showExamples}
      options={showExamples ? examples : found.places}
      groupBy={showExamples ? () => "Examples" : undefined}
      filterOptions={(all) => all} // the server has already matched them
      getOptionLabel={(option) => (typeof option === "string" ? option : option.name)}
      getOptionKey={(option) =>
        typeof option === "string" ? option : `${option.lat},${option.lon}`
      }
      inputValue={value.name}
      onInputChange={(_, name, reason) => {
        if (reason === "input") handleTyping(name);
      }}
      onChange={(_, picked) => handlePick(picked)}
      renderInput={(params) => (
        <TextField
          {...params}
          label={label}
          placeholder={placeholder}
          required
          error={Boolean(error)}
          helperText={error}
        />
      )}
    />
  );
}
