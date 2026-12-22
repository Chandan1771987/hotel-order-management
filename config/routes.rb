Rails.application.routes.draw do

  devise_for :users, controllers: { registrations: 'users/registrations' }
  resources :order_delivery_info, only: [:index, :create, :show, :update, :edit, :new, :destroy]

  resources :order_payment_info, only: [:index, :create, :show, :update, :edit, :new, :destroy]

  resources :orders, only: [:index, :create, :show, :update, :destroy, :edit, :new] do
    patch :status, on: :member
  end

  resources :menu_items, only: [:index, :create, :show, :update, :destroy, :edit, :new]

  resources :customer_infos, only: [:index, :create, :show, :update, :destroy, :edit, :new]
  namespace :admin do
    root to: "dashboard#show"
    resource :earnings, only: :show
    resource :analytics, only: :show
    resources :popular_items, only: :index
    resources :users, only: [:index, :update] do
      patch :approve, on: :member
    end
  end

  root to: "orders#index"
  # For details on the DSL available within this file, see https://guides.rubyonrails.org/routing.html
end
