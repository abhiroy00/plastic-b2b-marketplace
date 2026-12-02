import { createApi } from '@reduxjs/toolkit/query/react';
import type { LoginRequest, Organization, Paginated, User } from '@/types/api';
import { baseQueryWithReauth } from './baseQuery';

export const api = createApi({
  reducerPath: 'api',
  baseQuery: baseQueryWithReauth,
  tagTypes: ['Me', 'Organizations'],
  endpoints: (build) => ({
    getMe: build.query<User, void>({
      query: () => '/auth/me/',
      providesTags: ['Me'],
    }),
    login: build.mutation<User, LoginRequest>({
      query: (body) => ({ url: '/auth/login/', method: 'POST', body }),
      invalidatesTags: ['Me'],
    }),
    logout: build.mutation<void, void>({
      query: () => ({ url: '/auth/logout/', method: 'POST' }),
    }),
    getOrganizations: build.query<Paginated<Organization>, { page?: number } | void>({
      query: (params) => ({ url: '/organizations/', params: params ?? {} }),
      providesTags: ['Organizations'],
    }),
  }),
});

export const { useGetMeQuery, useLoginMutation, useLogoutMutation, useGetOrganizationsQuery } = api;
