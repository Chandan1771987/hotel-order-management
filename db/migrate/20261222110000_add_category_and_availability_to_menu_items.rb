class AddCategoryAndAvailabilityToMenuItems < ActiveRecord::Migration[6.0]
  def change
    add_column :menu_items, :category, :string, null: false, default: 'Uncategorised'
    add_column :menu_items, :available, :boolean, null: false, default: true
  end
end
