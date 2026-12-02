import { configureStore, createSlice, type PayloadAction } from '@reduxjs/toolkit';
import { api } from '@/api/api';

interface UiState {
  sidebarOpen: boolean;
}

const uiSlice = createSlice({
  name: 'ui',
  initialState: { sidebarOpen: false } as UiState,
  reducers: {
    setSidebarOpen: (state, action: PayloadAction<boolean>) => {
      state.sidebarOpen = action.payload;
    },
  },
});

export const { setSidebarOpen } = uiSlice.actions;

export function makeStore() {
  return configureStore({
    reducer: { [api.reducerPath]: api.reducer, ui: uiSlice.reducer },
    middleware: (getDefault) => getDefault().concat(api.middleware),
  });
}

export const store = makeStore();
export type AppStore = ReturnType<typeof makeStore>;
export type RootState = ReturnType<AppStore['getState']>;
export type AppDispatch = AppStore['dispatch'];
